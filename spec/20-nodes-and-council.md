# 20 Nodes and council

Nodes are the machines the factory runs on. Any trusted Linux machine joins with one command and does work; three of them form a node council that elects one lead, so the factory survives the loss of a machine without ever having two leads.

## Responsibility

- **Owns:** joining, draining and removing nodes, capacity reservations, where each sandbox runs, the lead election, and replication of the ledger.
- **Does not own:** what to run (routers), sandbox isolation ([part 17](17-execution-environment.md)), or the content of the ledger ([part 11](11-ledger.md)).

## Roles

| Role | Does | Holds |
| --- | --- | --- |
| Worker node | Runs build sandboxes for the lead, and verifier sandboxes once the owner trusts it to verify | Its own device key; no provider or GitHub credential |
| Council node | Keeps a full copy of the ledger, votes, can become lead; may also run sandboxes | Its own provider logins, and shared keys encrypted to its device key |
| Lead | The one council node that runs the control plane: dispatches, writes the ledger, sends effects | The same as any council node |
| Inference node | Serves local models to the broker; not a worker node by default | No factory credential |

A node council is a group of machines. It is not the model council that answers questions in [part 13](13-model-registry-and-provider-cron.md). **Models never vote on the lead**: rules decide, models observe.

| Council-ready nodes | Voters | If the lead is lost |
| --- | --- | --- |
| 1 or 2 | 1 | The owner restores the ledger on another node by hand, after the old lead's credentials are revoked ([Failure and recovery](#failure-and-recovery)). Two machines cannot tell a dead peer from a broken link, so they never elect |
| 3 | 3 | The other two elect a new lead |
| 4 or more | 3 | The same; the rest are worker nodes or standbys |

## Behaviour

1. **Join.** `factory invite` prints one command with a one-time code that expires after 15 minutes. The command also carries the installer's hash and the release key's fingerprint, and stops before running anything that does not match. `--voter-only` invites a machine that will run no sandboxes. Run on the new machine, it installs a signed release, joins the private network, creates a device key, runs the host probe ([part 17](17-execution-environment.md)) and starts the node service. Every machine joins as a worker node. The installer checks the release's signature, and says beforehand what it will change.
2. **Leave.** `factory drain <node>` gives it no new work and lets running attempts finish. `factory leave`, run on the node, drains it, hands over any council seat and then revokes its key. `factory remove <node>` is for a lost machine: its key is revoked and its attempts are fenced off. If it was a council node or a standby that held credentials, revoking its device key does not take back what it could already read: the owner is asked to end its provider sessions and rotate every shared key, and with `--compromised` nothing is sent outside until that is confirmed. A change that would leave the council without a majority is refused.
3. **Connections go outwards.** Nodes dial the lead over the private network (Tailscale); nothing listens on the public internet and no router needs a change. Each side proves its device key on every connection. A worker node knows every council address, so it finds a new lead by itself.
4. **Reserve the whole run.** Before the first model call, the lead reserves CPU, memory and disk for the whole run (install, build and every verifier tree, as if no copy shared its contents once written) on one node, in the same ledger transaction as the plan quota ([part 11](11-ledger.md)). If that node is not trusted to verify, the verifier's share is reserved on a trusted node in the same transaction; the task waits until both have room. When no node has room, the task waits; it does not fail and spends nothing. Free disk and memory are also read on the node at start, because other programs use them too.
5. **Slots, not lanes, hold hardware.** A lane holds file claims for as long as its task lives. A slot is a reservation that exists only while a run needs it. The disk of a run is the sum of all its trees, and is the hard limit of the run's directory; each sandbox in it also keeps its own limit from the profile. Memory is the largest sandbox that runs at one time. So the reservations on a node can never add up to more than it has. CPU is a share, because a builder mostly waits for its model. Measured use of the repository's last 20 runs may raise a reservation, and lowers it only down to the largest use seen plus a quarter.
6. **Placement.** Among nodes that have room and may hold the task's effective data class (a security issue in a public repository counts as security, [part 12](12-policy-file.md)), the lead prefers one with the warm image, then the one with the most free memory. The verifier always has its own sandbox, on the node that holds its reservation.
7. **Trust to verify.** A sandbox protects the node from the candidate, not the factory from the node: whoever controls a machine can forge a report. So verdicts and stored base results count only from a node the owner has trusted to verify (`factory trust <node>`); council nodes are trusted by their approval. Such a node fetches the exact candidate and the pinned plan itself. Other nodes return candidates only.
8. **Election.** The council uses Raft through the `openraft` library inside the factory binary, pinned to one version behind a small interface of our own. The Raft leader is the lead, and the Raft term identifies its leadership; there is no second election or separate lock. Each attempt has its own fence, a number bound to its node: a new lead that adopts the attempt keeps it, and giving the task to another node raises it first. Results and model calls need the current number and that node's key. An elected lead that is not the best suited healthy voter hands over once: preferred are nodes marked always on, then the measured uptime, then free capacity, then the node id. It never hands over just because the numbers moved a little.
9. **Commit before act.** The lead prepares each ledger transaction as one entry with all its values fixed (ids, times, rows). The entry counts only once Raft reports it committed. Each council node applies committed entries in order, with the applied position in the same SQLite transaction. Only then may anything be dispatched or sent.
10. **Losing a worker node.** Its attempts are fenced off after 2 minutes of silence and resume elsewhere from the last checkpoint. A late result carries an old fence and is refused.
11. **Losing the lead.** Sandboxes keep running. Their model calls fail until a new lead's broker answers; an attempt that gets none for 10 minutes ends at its checkpoint. The new lead adopts running attempts whose fence is still current in the ledger; what ran on the lost machine itself starts again from its checkpoint.
12. **Effects across a change of lead.** The lead sends an effect only while it has confirmed its majority within the lease and the lease outlasts the request timeout. A new lead waits out one lease and one request timeout, then reads the destination for every open intent before it sends anything ([part 11](11-ledger.md)). A paused old lead can still send late, and no lease prevents that. So after a change of lead, part 11's automatic resend applies only where GitHub itself refuses a duplicate or stale write: a push or merge bound to an exact commit, and a pull request for its branch. Any other effect that is proved absent waits until the old lead has reconnected and stepped down, or the owner answers.
13. **No majority, no action.** A lead that cannot reach a majority stops dispatching and sending at once. Sandboxes finish and keep their results on the node. The dead-man switch tells the owner.

## Joining the council

A council seat gives access to credentials, so the owner grants it; capacity is only measured.

1. The lead scores every joined node over 7 days: at least 99% reachable, 20 GB free, and password login over SSH turned off. Disk speed is measured with a small test file that the node writes and syncs every hour, because it holds no ledger yet: 99 of 100 writes within 10 ms. A node that runs sandboxes also needs that space free after its reserve, and no sandbox failure caused by the host. The present lead counts as one of the three.
2. When three nodes qualify, the owner is asked once, with the three names and what each will hold ([part 15](15-human-channel.md)). One answer approves the council. The same question may name standbys.
3. The owner logs in to each plan on each council node. Logins are never copied: two machines sharing one refresh token log each other out. Shared keys (API keys, the GitHub App key) are encrypted to each council node's device key.
4. An approved standby that holds a full copy replaces a voter that has been lost for 30 minutes, one change at a time, and only while a majority is alive. A node nobody approved never gets a seat.

## Storage on a node

- **Shared copies.** The runs directory sits on a filesystem that can share file contents between copies (XFS with reflinks). An XFS image file is enough on a host that uses another one. A run copies its dependencies five times, so this is the largest saving; the install itself is still written once. It saves time and wear, not reservations: a run reserves the full size everywhere, because a copy may be rewritten.
- **Limits per run.** XFS project quotas limit each run's directory. Watching the host's free space is only the fallback: with two runs it can stop the wrong one.
- **No swap.** A sandbox gets no swap, and none starts when the node's own memory reserve would be touched.
- **Expiry.** Dependency trees go at the end of every run. Checkouts and Git directories stay 14 days, transcripts 90 days, and each repository keeps its two newest warm images. A parked issue does not stop this: its checkpoint is on the factory fork and its reports stay, which is all a resume needs. An expiry is recorded, and never touches a run with an open effect.

## Outputs

`node.joined`, `node.probed`, `node.draining`, `node.left`, `node.removed`, `node.lost`, `slot.reserved`, `slot.released`, `council.proposed`, `council.approved`, `council.changed`, `lead.elected`, `lead.lost`, `run.expired`.

## Who does the work

Rules and host scripts only.

## People

Running the join command, approving the council, logging in to plans on each council node, and rotating keys after a council node is lost.

## Never

- Run two leads, or let two machines elect one.
- Let a model or a score grant a council seat.
- Copy a login between machines, or give a worker node an upstream credential.
- Dispatch or send before the entry that allows it is committed.
- Accept a verdict from a node the owner has not trusted to verify.
- Give a node work whose data class it may not hold.

## Failure and recovery

| Loss | Result |
| --- | --- |
| One worker node | Its tasks resume elsewhere; the owner reads it in the digest |
| One of three voters | Work continues; the owner is told, because the next loss stops the factory |
| Two of three voters | Everything stops safely; the owner brings one back. Restoring a backup instead starts a new council, also when it had one voter: the old voters' credentials are revoked first, the cluster gets a new identity that old voters cannot rejoin without discarding their copy, and [part 11](11-ledger.md)'s restore rules apply |
| The home connection | Nodes at home cannot reach GitHub or outside providers; work waits. One voter outside cannot lead alone |

Every voter must run a version that can read a new ledger schema before the lead migrates it. A node with another protocol version drains and updates first.

## Dials

Shares per slot class; memory, CPU and disk each node keeps for itself; data classes a node may hold; lease, silence and grace times; council thresholds; expiry times.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| ND1 | A new machine runs the invite command | It appears as a worker node after a passing probe, with no provider or GitHub credential on it |
| ND2 | The same invite code is used again, or after 15 minutes | Refused |
| ND3 | The downloaded release has a wrong signature | Nothing is installed |
| ND4 | A run needs 9 GB of disk; no node has it free | The task waits; no model is called; no budget is spent |
| ND5 | Two tasks ask for the last free slot at the same moment | One reservation succeeds; the other waits |
| ND6 | A worker node loses power during a build | Fenced after 2 minutes; the task resumes from its checkpoint on another node |
| ND7 | That node returns and delivers its result | Refused: old fence |
| ND8 | The lead of a council of three is switched off while a verification runs on another node | A new lead is elected; the verification keeps its fence and is adopted, not repeated |
| ND9 | The network splits; the old lead is alone | It stops dispatching and sending; the other two elect a lead |
| ND10 | The old lead was paused after its lease check and pushes late | GitHub refuses it if the branch has moved; if it lands, the new lead finds it by reading. No second candidate reaches the branch |
| ND11 | The lead crashes after preparing an entry that was never committed | Nothing was dispatched or sent for it; the new lead decides afresh |
| ND12 | Two nodes only, and the lead is lost | No election; the owner is told how to restore |
| ND13 | A node passes every council threshold, and the owner has not approved it | It stays a worker node |
| ND14 | An approved standby holds a full copy and a voter has been gone for 30 minutes | It takes the seat; with no majority alive, nothing changes |
| ND15 | `factory leave` or `factory remove` names a voter while another voter is down | Its work drains; the change of seats is refused |
| ND16 | One run fills its disk while another runs beside it | Only the first is stopped |
| ND17 | A checkout is 15 days old; its issue is parked and has no open effect | Deleted and recorded; the issue later resumes from its checkpoint on the fork |
| ND18 | A node that is not trusted to verify returns a GREEN report | Not accepted as a verdict; the candidate is verified on a trusted node |
| ND19 | A comment was sent just before the lead was lost, and the new lead proves it absent | Not resent until the old lead has stepped down or the owner answers |
| ND20 | A backup was restored as a new council, and two old voters come back | They cannot rejoin or send; they discard their copy first |
| ND21 | The installer does not match the hash in the invite command | Nothing runs |
| ND22 | A security issue in a public repository; the free node may hold public data only | Not placed there, neither its build nor its verification |
| ND23 | The only lead is cut off but alive, and the owner restores the ledger elsewhere | The restore does not dispatch or send until the owner confirms the old lead's credentials are revoked |
| ND24 | A voter-only node passes the thresholds that apply to it | It counts towards the three; no sandbox is ever placed on it |

## Decisions

- One lead at a time replaces one host. Every machine joins as a worker node with one command, and three council nodes elect the lead (direction from the owner, 2026-12-24; the details here are proposed and take effect when the owner merges this change).
- Raft inside the factory binary was chosen over rqlite: one program and one election, and the ledger keeps its transactions. The price is that we own log storage, snapshots and upgrades, and that `openraft` may change its interface before 1.0.
- The owner's machines (2026-12-24): a home server that is always on and a VPS run the factory; a separate home machine serves local inference. Proposed: the home server is the first lead, and the VPS joins once its disk and load are cleaned up.
- The inference machine is the third voter. It runs no sandboxes and is the last choice for lead (owner, 2026-12-24).
- Built in three steps (N1 to N3, [milestones](milestones.md)). N1 already has the fence, the lease and a protocol that allows the lead to change, so later steps do not touch worker nodes.
