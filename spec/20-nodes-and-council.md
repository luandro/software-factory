# 20 Nodes and council

Nodes are the machines the factory runs on. Any trusted Linux machine joins with one command and does work; three of them form a node council that elects one lead, so the factory survives the loss of a machine without ever having two leads.

## Responsibility

- **Owns:** joining, draining and removing nodes, capacity reservations, where each sandbox runs, the lead election, changes of council seats, and replication of the ledger.
- **Does not own:** what to run (routers), sandbox isolation ([part 17](17-execution-environment.md)), or the content of the ledger ([part 11](11-ledger.md)).

## Roles

| Role | Does | Holds |
| --- | --- | --- |
| Worker node | Runs build sandboxes for the lead, and verifier sandboxes once the owner trusts it to verify | Its own device key; no provider or GitHub credential |
| Council node | Keeps a full copy of the ledger, votes, can become lead; may also run sandboxes | Its own provider logins, and shared keys encrypted to its device key |
| Lead | The one council node that runs the control plane: dispatches, writes the ledger, sends effects | The same as any council node |
| Inference node | Serves local models to the broker; not a worker node by default. Its host may also be a council node | The inference service holds no factory credential, also when its host is a council node |

A node council is a group of machines. It is not the model council that answers questions in [part 13](13-model-registry-and-provider-cron.md). **Models never vote on the lead**: rules decide, models observe.

| Council-ready nodes | Voters | If the lead is lost |
| --- | --- | --- |
| 1 or 2 | 1 | The owner restores the ledger on another node by hand, after the old lead's credentials are revoked ([Failure and recovery](#failure-and-recovery)). Two machines cannot tell a dead peer from a broken link, so they never elect |
| 3 | 3 | The other two elect a new lead |
| 4 or more | 3 | The same; the rest are worker nodes |

## Behaviour

1. **Join.** `factory invite` prints one command with a one-time code that expires after 15 minutes. The command also carries the installer's hash and the release key's fingerprint, and stops before running anything that does not match. `--voter-only` invites a machine that will run no sandboxes. Run on the new machine, it installs a signed release, joins the private network, creates a device key, runs the host probe ([part 17](17-execution-environment.md)) and starts the node service. The installer checks the release's signature, and says beforehand what it will change.

   The code is used up in one ledger transaction, which binds it to the new device key; the ledger and the logs hold only its hash. Whoever holds the code could use it first, so the machine gets no work yet: `factory invite` waits, shows the fingerprint of the device key that used the code, and the owner says yes when the new machine shows the same one. After a no, or no answer before the code expires, the key is refused for good and the owner is asked to take that machine off the private network. After a yes, the machine is a worker node.
2. **Leave.** `factory drain <node>` gives it no new work and lets running attempts finish. `factory leave`, run on the node, drains it and then revokes its key. `factory remove <node>` is for a lost machine: its key is revoked, its attempts are fenced off, and the owner is asked to take it off the private network. If it was a council node, revoking its device key does not take back what it could already read: the owner is also asked to end its provider sessions and rotate every shared key. For a council node, both commands take effect together with the change of seats ([Changing a seat](#changing-a-seat)); the next command does not wait for it.

   **Compromised.** `factory remove <node> --compromised` does not drain and does not wait for a change of seats. Every node that gets the command closes its connections to that machine and refuses all its messages, its votes included. Its unfinished work is thrown away, and its verdicts on work that has not merged are repeated elsewhere. The owner takes it off the private network first, which also cuts it off from nodes that are switched off now. For a council node, nothing is dispatched or sent outside until the owner confirms that its provider sessions, tokens and shared keys are revoked. If too few voters are left for a majority, the factory stops and the owner restores ([Failure and recovery](#failure-and-recovery)). Raft guards against machines that fail, not machines that lie: if the node was the lead after the break-in, the owner restores a backup from before it.
3. **Connections go outwards.** Nodes dial the lead over the private network (Tailscale); nothing listens on the public internet and no router needs a change. Each side proves its device key on every connection. A worker node knows every council address, so it finds a new lead by itself.
4. **Reserve the whole run.** Before the first model call, the lead reserves CPU, memory and disk for the whole run (install, build and every verifier tree, as if no copy shared its contents once written). The build share goes on a node that may build it, the verifier share on a node trusted to verify; one node may hold both. Both shares, the plan quota and the file claims are reserved in one ledger transaction ([part 11](11-ledger.md)): all of them, or nothing. When there is no room, the task waits; it does not fail and spends nothing. Free disk and memory are also read on the node at start, because other programs use them too.
5. **Slots, not lanes, hold hardware.** A lane holds file claims until it finishes or pauses (D5, [part 03](03-issue-pool-and-dispatcher.md)); a paused task takes its claims again before it resumes. A slot is a reservation that exists only while a run needs it. The disk of a run is the sum of all its trees, and is the hard limit of the run's directory; each sandbox in it also keeps its own limit from the profile. Memory is the largest sandbox that runs at one time. So the reservations on a node can never add up to more than it has. CPU is a share, because a builder mostly waits for its model. Measured use of the repository's last 20 runs may raise a reservation, and lowers it only down to the largest use seen plus a quarter.
6. **Placement.** Among nodes that have room and may hold the task's effective data class (a security issue in a public repository counts as security, [part 12](12-policy-file.md)), the lead prefers one node for both shares, then one with the warm image, then the one with the most free memory. The verifier always has its own sandbox, on the node that holds its reservation.
7. **Trust to verify.** A sandbox protects the node from the candidate, not the factory from the node: whoever controls a machine can forge a report. So verdicts and stored base results count only from a node the owner has trusted to verify (`factory trust <node>`); council nodes are trusted by their approval. Such a node fetches the exact candidate and the pinned plan itself. Other nodes return candidates only.
8. **Election.** The council uses Raft through the `openraft` library inside the factory binary, pinned to one version behind a small interface of our own. The Raft leader is the lead, and the Raft term identifies its leadership; there is no second election or separate lock. Each attempt has its own fence, a number bound to its node: a new lead that adopts the attempt keeps it, and giving the task to another node raises it first. Results and model calls need the current number and that node's key. A healthy lead stays the lead until it fails, is drained, or the owner asks for another with `factory lead <node>`. Measured capacity never moves it. The owner's approval of the council also fixes an order of preference. A drained lead first finishes its open requests, then hands over to the first healthy voter in that order. In an election the last one in the order waits longer before it stands, so it normally wins only when no other voter can.
9. **Commit before act.** The lead prepares each ledger transaction as one entry with all its values fixed (ids, times, rows). The entry counts only once Raft reports it committed. Each council node applies committed entries in order, with the applied position in the same SQLite transaction. Only then may anything be dispatched or sent.
10. **Losing a worker node.** Its attempts are fenced off after 2 minutes of silence and resume elsewhere from the last checkpoint. A late result carries an old fence and is refused.
11. **Losing the lead.** Sandboxes keep running. Their model calls fail until a new lead's broker answers; an attempt that gets none for 10 minutes ends at its checkpoint. The new lead adopts running attempts whose fence is still current in the ledger; what ran on the lost machine itself starts again from its checkpoint. A finished check counts when its reports are in the ledger; if a larger evidence file was lost with the machine, that check runs again ([part 07](07-build-loop-and-checks.md)).
12. **No action without a fresh majority.** There is no lease: a lead never trusts a clock to say it still leads. Committing an entry needs a majority, so the commit is the confirmation. Each dispatch, model call and external action has its own commit just before it. A commit serves one action, and is void after a restart, a suspend or 5 seconds. The 5 seconds start before the entry is submitted to Raft, on a clock that also runs while the machine sleeps, so a late confirmation authorizes nothing. The action is then not started; an effect already marked sent is read back like one with a lost reply ([part 11](11-ledger.md)).
13. **Effects across a change of lead.** A machine can still fall asleep between that check and the request, and no check on the machine itself prevents it. The destination does: with a council, the factory writes to GitHub only with GitHub App tokens, which end within one hour. The sender gets the token first, commits second and sends last, so an old lead that wakes up holds at most a token that is running out, and cannot get a new one for that request. So a new lead holds every external write until the old lead has restarted its sender and rejoined as a follower, or one hour and the settle delay have passed since the election that replaced it. Each new lead also inherits every outstanding wait from earlier terms; a sender that restarts and rejoins clears only its own wait. Only when every earlier sender is cleared in one of these two ways does the new lead read the destination for every open intent and send. Building goes on meanwhile; work that needs a held write waits. A message to the owner does not wait, because a repeat does no harm. A destination whose credentials do not end by themselves waits for every earlier lead that could still send, or for the owner to revoke them. If the owner withdraws a permission during the wait, the answer says that an earlier request may still land until the wait is over.
14. **Model calls of an old lead.** The broker starts a model call only after its own commit. An open stream needs a fresh majority confirmation every 30 seconds, counted from the start of the last successful confirmation request; without one the broker closes it. A late confirmation, by the 5-second rule above, renews nothing. So a lead that is cut off closes its streams within 30 seconds, or when it wakes up; whether the provider stops counting at once is not guaranteed. The new lead keeps the quota of a fenced attempt, and of any call whose use was never recorded, reserved until the real use is known, or counts the whole reservation as used.
15. **No majority, no action.** A lead learns that it lost its majority when a commit or a confirmation fails, not at the moment the network splits. From then on it dispatches and sends nothing. Sandboxes finish and keep their results on the node. The dead-man switch tells the owner.

## Joining the council

A council seat gives access to credentials, so the owner grants it; capacity is only measured.

1. The lead scores every joined node over 7 days: at least 99% reachable, 20 GB free, and password login over SSH turned off. Disk speed is measured with a small test file that the node writes and syncs every hour, because it holds no ledger yet: 99 of 100 writes within 10 ms. A node that runs sandboxes also needs that space free after its reserve, and no sandbox failure caused by the host. The present lead counts as one of the three.
2. When three nodes qualify, the owner is asked once, with the three names, what each will hold and the order of preference for lead ([part 15](15-human-channel.md)). One answer approves the council.
3. The owner logs in to each plan on each council node. Logins are never copied: two machines sharing one refresh token log each other out. Shared keys (API keys, the GitHub App key) are encrypted to each council node's device key. The control plane and the broker run under accounts of their own ([part 11](11-ledger.md)); no other service on that host, local inference included, can read their files or keys.
4. A node nobody approved never gets a seat.

### Changing a seat

The owner approves every change of seats. There are no standbys, and nothing replaces a voter by itself: with one of three lost the factory still works, and the owner is told.

1. The new machine joins as a learner: it receives the committed log and has no vote.
2. When it has caught up, the lead makes the change with the library's own membership change, which needs a majority of the old voters and of the new ones. The first council forms the same way, from one voter to three.
3. If the lead is lost halfway, the next lead finishes the change from the log.
4. A council node leaves only when a replacement takes its seat in the same change, or when the owner takes the council back to one voter.
5. Without a majority there is no change. Nobody edits a list of voters by hand; the only other way is a restore.

## Storage on a node

- **Shared copies.** The runs directory sits on a filesystem that can share file contents between copies (XFS with reflinks). An XFS image file is enough on a host that uses another one. A run copies its dependencies five times, so this is the largest saving; the install itself is still written once. It saves time and wear, not reservations: a run reserves the full size everywhere, because a copy may be rewritten.
- **Limits per run.** XFS project quotas limit each run's directory. Watching the host's free space is only the fallback: with two runs it can stop the wrong one.
- **No swap.** A sandbox gets no swap, and none starts when the node's own memory reserve would be touched.
- **Expiry.** Dependency trees go at the end of every run. Checkouts and Git directories stay 14 days, transcripts 90 days, and each repository keeps its two newest warm images. A parked issue does not stop this: its checkpoint is on the factory fork and its reports stay, which is all a resume needs. An expiry is recorded, and never touches a run with an open effect.

## Outputs

`node.joined`, `node.confirmed`, `node.probed`, `node.draining`, `node.left`, `node.removed`, `node.quarantined`, `node.lost`, `slot.reserved`, `slot.released`, `council.proposed`, `council.approved`, `council.changed`, `lead.elected`, `lead.lost`, `run.expired`.

## Who does the work

Rules and host scripts only.

## People

Running the join command and confirming the fingerprint, approving the council and every change of seats, logging in to plans on each council node, and rotating keys after a council node is lost.

## Never

- Run two leads, or let two machines elect one.
- Let a model or a score grant a council seat.
- Copy a login between machines, or give a worker node an upstream credential.
- Dispatch or send before the entry that allows it is committed.
- Give work to a machine whose fingerprint the owner has not confirmed.
- Change the voters without a majority, or by hand.
- Accept a verdict from a node the owner has not trusted to verify.
- Give a node work whose data class it may not hold.

## Failure and recovery

| Loss | Result |
| --- | --- |
| One worker node | Its tasks resume elsewhere; the owner reads it in the digest |
| One of three voters | Work continues; the owner is told, because the next loss stops the factory. Losing the host of the inference service is the same loss when it is a voter; stopping only the inference service is not |
| Two of three voters | Everything stops safely; the owner brings one back, or restores a backup |
| The home connection | Nodes at home cannot reach GitHub or outside providers; work waits. One voter outside cannot lead alone |

**Restoring a backup** starts a new cluster, also when the old one had one voter. The backup may hold trust the owner has since taken away, so the restore brings none of it back:

1. Before the restored cluster is enabled, the owner isolates all other old voters from one another and from the workers, and revokes their upstream access; otherwise two of them could elect a lead of the old cluster. A returning machine discards its old council state before it gets network access again. The cluster gets a new identity, and refuses machines and entries of the old one.
2. Every membership, trust to verify, council approval, invitation and attempt fence ends. Each machine joins again with a new device key and the owner's confirmation, and gets trust or a seat again only from the owner.
3. The owner revokes the old provider sessions, tokens and shared keys. Nothing is dispatched or sent until the owner confirms that.
4. [Part 11](11-ledger.md)'s restore rules apply to everything else.

Every voter must run a version that can read a new ledger schema before the lead migrates it. A node with another protocol version drains and updates first.

## Dials

Shares per slot class; memory, CPU and disk each node keeps for itself; data classes a node may hold; confirmation, silence and grace times; council thresholds; expiry times.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| ND1 | A new machine runs the invite command, and the owner confirms its fingerprint | It appears as a worker node after a passing probe, with no provider or GitHub credential on it |
| ND2 | The same invite code is used again, or after 15 minutes | Refused |
| ND3 | The downloaded release has a wrong signature | Nothing is installed |
| ND4 | A run needs 9 GB of disk; no node has it free | The task waits; no model is called; no budget is spent |
| ND5 | Two tasks ask for the last free slot at the same moment | One reservation succeeds; the other waits |
| ND6 | A worker node loses power during a build | Fenced after 2 minutes; the task resumes from its checkpoint on another node |
| ND7 | That node returns and delivers its result | Refused: old fence |
| ND8 | The lead of a council of three is switched off while a verification runs on another node | A new lead is elected; the verification keeps its fence and is adopted, not repeated |
| ND9 | The network splits; the old lead is alone | Its next commit fails, so it dispatches and sends nothing more, also when an earlier confirmation arrives late; the other two elect a lead |
| ND10 | The old lead falls asleep just before a request; a new lead is elected, the owner withdraws the permission, and the old lead wakes after the wait and sends | The destination refuses: the token has ended. Until the wait was over the new lead sent nothing, and the owner was told that the request might still land |
| ND11 | The lead crashes after preparing an entry that was never committed | Nothing was dispatched or sent for it; the new lead decides afresh |
| ND12 | Two nodes only, and the lead is lost | No election; the owner is told how to restore |
| ND13 | A node passes every council threshold, and the owner has not approved it | It stays a worker node |
| ND14 | A voter has been gone for a day; the owner approves a replacement | It catches up as a learner, then takes the seat; before the approval, or with no majority alive, no seat changes |
| ND15 | `factory leave` or `factory remove` names a voter while another voter is down | The change of seats is refused, with the reason; the voter keeps its seat and its work |
| ND16 | One run fills its disk while another runs beside it | Only the first is stopped |
| ND17 | A checkout is 15 days old; its issue is parked and has no open effect | Deleted and recorded; the issue later resumes from its checkpoint on the fork |
| ND18 | A node that is not trusted to verify returns a GREEN report | Not accepted as a verdict; the candidate is verified on a trusted node |
| ND19 | A comment was sent just before the lead was lost | The new lead reads GitHub only after the wait, also when a second election follows and only the second lead rejoins; proved absent then, it is resent once |
| ND20 | A backup was restored as a new cluster, and two old voters come back together | They stay isolated, so they elect no lead and send nothing; each discards its old council state before it gets network access |
| ND21 | The installer does not match the hash in the invite command | Nothing runs |
| ND22 | A security issue in a public repository; the free node may hold public data only | Not placed there, neither its build nor its verification |
| ND23 | The only lead is cut off but alive, and the owner restores the ledger elsewhere | The restore does not dispatch or send until the owner confirms the old lead's credentials are revoked |
| ND24 | A voter-only node passes the thresholds that apply to it | It counts towards the three; no sandbox is ever placed on it |
| ND25 | The lead is cut off from the council, but still reaches a worker and has a model stream open | It starts no new call and closes the stream within 30 seconds of the start of its last successful confirmation request; the attempt's quota stays reserved until its use is known or counted in full |
| ND26 | A node trusted to verify was removed after the backup that is restored | It is not a member and not trusted; its reports are refused |
| ND27 | Somebody else uses the invite code first | The fingerprints differ, the owner says no, and that machine never gets work; the owner makes a new invite |
| ND28 | One voter is off and the owner removes another with `--compromised` | It is refused at once although the seat cannot change; nothing is sent outside; without a majority the owner restores |
| ND29 | The lead is lost after a verification, and the evidence video was only on it | The reports are read from the ledger; the check that made the video runs again before review relies on it |
| ND30 | A healthy lead has less free capacity than another voter | It stays the lead |
| ND31 | The lead crashes halfway through a change of seats | The next lead finishes it from the log; at no moment can two groups each elect a lead |
| ND32 | The inference service on a voter is stopped, or tries to read the broker's files | The vote stays; the read is refused |

## Decisions

- One lead at a time replaces one host. Every machine joins as a worker node with one command, and three council nodes elect the lead (direction from the owner, 2026-12-24; the details here are proposed and take effect when the owner merges this change).
- Raft inside the factory binary was chosen over rqlite: one program and one election, and the ledger keeps its transactions. The price is that we own log storage, snapshots and upgrades, and that `openraft` may change its interface before 1.0.
- The owner's machines (2026-12-24): a home server that is always on and a VPS run the factory; a separate home machine serves local inference. Proposed: the home server is the first lead, and the VPS joins once its disk and load are cleaned up.
- The inference machine is the third voter. It runs no sandboxes and is the last choice for lead (owner, 2026-12-24).
- Left out on purpose, for three home machines and one owner: standbys, automatic replacement of a voter, automatic handover by measured capacity, and leases (proposed 2026-12-27). The price is that the owner replaces a lost voter, and that outside writes wait up to about an hour after a lead is lost.
- Built in three steps (N1 to N3, [milestones](milestones.md)). N1 already has the fence and a protocol that allows the lead to change, so later steps do not touch worker nodes.
