# Notebook

What happened, in order. Times are IST, 1 January 2027. Entries up to 12:48 were written up at 12:48 from the
timestamped logs, the later ones as they happened. Mistakes are left in, with what they would have done to the result.

**before the first run.** Checked that `execute_solo(repo, task, [feature])` takes a single feature, so nobody has to
fork the benchmark. Built both prompts through the real adapter with a fake container and diffed everything it would
have sent: one paragraph differs, the other 6 commands are identical.

**CooperBench surprises.** (1) `run_patch_test(None)` quietly tests the reference patch. So "no patch fails" looked
like "no patch passes". Call the runner directly instead. (2) Container cleanup does not work on Windows, so we remove
our own. (3) The adapter takes whichever login it finds first. (4) The agent can read its own token, so every saved
file is searched for it after the run.

**11:18 setup run, untold.** click 2800 feature 1. 68/68, 4 steps, 53 s, $0.24.
**11:20 setup run, told.** 68/68, 4 steps, 45 s, $0.21. The two patches are byte for byte the same. Cute, and useless:
the task text more or less contains the solution. Need harder features. These two runs are not counted.

**first parser bug.** Read the first real log and the parser said "no edits". The agent does not use the Edit tool. It
writes a python script into a heredoc and runs that. Fixed, with a test.

**11:28 the plan.** Rule first, then features: every task with an image under 300 MB, the two largest features of each
by added lines in the reference patch, fixed seed for task order and arm order. 10 tasks, 20 features, 40 runs. Wrote
down the measures and the analysis (`results/batch/PROTOCOL.md`) before starting.

**11:31 batch started.** One agent at a time, the next task is downloaded and checked meanwhile.

**11:44 run 3 fails.** jinja 1559 feature 3, 66/67. At 11:46 the told twin fails on the same test. The test wants
`priority=0` to look a text up once; the task says keep trying up to 10 levels and mentions no exception.

**11:56 somebody else reads the logs.** Nine runs read in full by a second reader, a Claude Sonnet agent told
to trust the raw log and not the parser. All nine are healthy. But the parser was wrong about "any test after the last
edit?" in 3 of 9, always in the same direction. `awk 'length>88' file.py` was read as writing to a file called 88. That
would have been a headline number and it would have been garbage. Fixed, the commands became tests, and the analysis now
reads the raw logs every time instead of a saved summary.

**12:34 run 29 fails with zero tests run.** Looked like broken setup. It is not: both hidden tests run and fail. The
benchmark's Go script has `set -e`, so a failing `go test` ends it before it prints anything. The verdict is right, the
saved output is empty. The told twin fails the same two tests at 12:37 on the same lines. The tests want the version
from `?version=v2`, which the task never mentions.

**12:43 run 33 fails, 12:44 its twin too.** dirty-equals 43 feature 6, 111/112, same assert. The test has a card number
with two spaces between the groups; the task says "common formatting variations".

**12:45 more parser bugs, same family.** Runs 10 to 32 read in full by two more readers. Four more runs misread: the agent deletes its own
temporary test, or copies the repo to /tmp and tries its patch there, and the parser called that an edit of the source.
Then found one myself: two heredocs in one command, and only the second was remembered. All fixed, all tests now. After
the fixes the parser agrees with the readers on all 32 runs read so far.

**a confound, found by the reader.** Claude Code sometimes tells its agent in the middle of a run that a command was
slow and that tests should run in parallel. That is the CLI, not this experiment. Counted it: it reaches the Go runs
only, and the same number in each arm.

**lesson so far.** The arms were kept identical with great care, and the thing that nearly broke the
result was a regex.

**12:50 done.** 40 of 40, every one on its first attempt. 17 of 20 pass in each arm, and they are the same 17. The last
eight logs are read too: no new disagreement with the parser. Told runs mention the other agent 9 times out of 20, untold
runs never.

**12:52 clean copy.** New folder with only the published files, new environment from `requirements.txt`. Tests pass and
`analyse` gives the same numbers. `plan` did not give the same file: Windows line endings. Fixed.

**12:53 from nothing.** In the clean copy: fetched one image by its digest, checked the feature's tests, installed the
CLI from scratch. 2/2 with the reference patch, fails without it.

**12:56 run path.** `told.py run` with a made-up login. The container starts, the API refuses, the container is gone
afterwards, and the made-up token is in none of the saved files. That is as far as the single file has been run: the 40
paid runs used the same code in several files.

**12:57 secrets.** 180 hits from gitleaks in the cleaned logs, all of them the name of one public API feature in Claude
Code's own request headers. The published logs now hold only what the agent was asked, did and wrote, and the count is 0.
