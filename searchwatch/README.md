This file is all Claude (Fable 5.2, Opus 5.5).

Codex revised the Scheduling section on 2026-12-03.

# What runs and watches the searches

The launcher, the estimators and the watcher of the long searches, behind the section "Search progress" of [the page](https://equipow.dreev.es). The search programs themselves are in [../engine/](../engine/) and [../searches/](../searches/). Every command below runs from the repository's root.

## Launching a search

- [track.py](track.py): the launcher that every search runs under, so that the page shows it with no code of its own. It writes the run's record to `runs/NAME.jsonl`, which git ignores, and does not change the search.

      python3 -B searchwatch/track.py run NAME SEARCH N:M [--found FILE] ESTIMATOR ... -- COMMAND ...
      python3 -B searchwatch/track.py adopt NAME SEARCH N:M [--found FILE] ESTIMATOR ... -- PID
      python3 -B searchwatch/track.py pause NAME

  N:M is the question the search asks: has some sequence of length N order M? SEARCH is a label for what is being tried (`formtree`, `tilt`): the runs of one label at one N:M are one search, one box of the page, so a restart takes its search's label and another kind of search at the same N:M takes another. ESTIMATOR is a Python script with its arguments. The tracker runs it when the run starts, every 5 minutes after, and once more when the run's command has ended (2026-11-13), so that a record's last estimate is of the search as it ended; each time it appends one estimate to the record: the time to go, the work done and the total work, and the probability that what is searched for exists, given none found so far. The page draws a search from those lines alone. track.py's docstring defines the record, and its functions are how the estimators and the watcher read one.

  `pause` marks a run's stop a pause: the run is stopped on purpose and its search goes on in a later run, from the work it kept. It appends one line to the run's record and stops nothing, so mark the run first, then stop it (SIGTERM to its tracker, whose pid is in the record's first line). The page then calls the search paused where it would say aborted, and counts the run among its paused ones. A run that has ended cannot be marked.

## Estimators

- [lindy.py](lindy.py): for a search that knows nothing but its age. Its time to go is Lindy's rule on its seconds of running, its work is its time, and its probability stays at the prior 0.5.

      python3 -B searchwatch/track.py run NAME SEARCH N:M searchwatch/lindy.py -- COMMAND ...

- [formtree_eta.py](formtree_eta.py): for a form-tree search. It counts the nodes checked in the search's verdicts, measures their rate from its own earlier estimates, and draws the tree's size from a work model made from dives. Of a finished tree (every start node's tree checked, nothing found) its estimate is exact: the total is the nodes checked, nothing is to go, and the probability is 0. [formtree_work.py](formtree_work.py) counts the work, and [chance.py](chance.py) turns the draws into the time to go and the probability.

      python3 -B searchwatch/track.py run NAME SEARCH N:M searchwatch/formtree_eta.py VERDICTS MODEL PRIOR -- COMMAND ...

- [sweep_eta.py](sweep_eta.py): for a sweep, [../searches/tilted/sweep.py](../searches/tilted/sweep.py), which enumerates fixed lists of cosets, each coset once. Its work is the nodes of the lists: those done, and those to come from the latest cosets' cost, which falls down a list. Its probability starts at the count model's (its expected witnesses, taken as Poisson) and falls by the expected witnesses in the cosets swept (each list's curve), at the enumeration's recovery. The sweep is the lists of its directory DIR, a curve `X.curve.json` with its log `X.jsonl` each, so every run of one sweep gives the same estimate, together with the lists of its plan that have not begun (`DIR/plan.jsonl`, a line a list: name, width, floor, count), which count by what the latest finished lists of their kind took; the time to go is all the nodes to come over the running lists' nodes a second, in a band that holds the measured spread of speed; its model is `DIR/model.json` (the count, its calibration on a control that could be counted, the recovery, and where they come from), read at every estimate, so a revised model needs no relaunch.

      python3 -B searchwatch/track.py run NAME SEARCH N:M --found DIR/found.jsonl searchwatch/sweep_eta.py DIR -- COMMAND ...

Every estimate states two probabilities besides its prior: `exists`, that what is searched for exists given none found so far, and since 2026-11-27 `finds`, that this search itself finds it before it has run its course. A form tree covers every case, so its `finds` is its `exists`; a sweep's is the chance in the cosets its lists have left, far below its `exists`; `lindy.py` states none (null). The page draws both in the probability graph.

## Updating a form-tree model (Codex, 2026-11-15)

An explicit model-change event can activate a new immutable file for a running search:

    python3 -B searchwatch/track.py model RUN_NAME MODEL.json

The record keeps the activation time, absolute path and SHA-256 hash. `formtree_eta.py` selects the model valid at its observation time and verifies those bytes. Earlier forecast lines and model files are preserved. The prover and tracker need no restart. A newly launched run must name the desired model in its estimator arguments; activation belongs to its recorded run. Restart the watcher after changing tracker code, before introducing a new event type.

[frontier_sample.py](frontier_sample.py) takes an explicitly frozen snapshot of unfinished node files, their prover library/wrapper/configuration, and hashes. It probes every node eight times, partitioned into at most sixteen balanced groups. Each group-round runs in a fresh process; solver caches may be shared within that block. A block's mean of scaled member estimates is the estimated sum for that group. All blocks must finish without censoring or OPEN results. The module's docstring specifies its snapshot contract.

    python3 -B searchwatch/frontier_sample.py SNAPSHOT.json NEW_OUTPUT_DIRECTORY WORKERS

Run a substantial sampling job through `track.py` with its own search label and `lindy.py` estimator. Sampling uses copies and supplies no proof verdicts. The groups are the probes' process partition only. Since 2026-11-16 each member is a unit of the model, with its own local discrepancy; until then the groups were the units, and a group finished only when all of its members did, which hid finished members from the model (`scratch/eta-fix-20261116/NOTES.md`). The original global discrepancy and other priors remain. These conditional bands have no empirical coverage guarantee.

[formtree_frontier.py](formtree_frontier.py) assembles verified probes and an exact checkpoint into a new model:

    python3 -B searchwatch/formtree_frontier.py SNAPSHOT.json OUTPUT_DIRECTORY NEW_MODEL.json

The snapshot also names its original unanchored model, includes `verdicts.prefix` among its hashed sources, and records the original roots, prefix byte/hash and task counts, and accounted nodes in `base`. At each estimate, only subsequent verdicts count beneath the new frontier; the old work is added exactly once. The checkpoint's groups, one member each since 2026-11-16, must cover its entire unfinished frontier without overlap. The original cumulative rate history and original completion condition remain intact. Recheck sampling stability and posterior effective sample size before activation. A future refresh can repeat this procedure from another frozen frontier; one rebase does not permanently solve late-tail prediction when a large member has only one branch left.

## Replaying completed forecasts (Codex, 2026-11-14)

[eta_replay.py](eta_replay.py) scores saved forecasts against completed form-tree verdict graphs. It does not rerun the prover, fit a model, or change live estimates.

    python3 -B searchwatch/eta_replay.py MANIFEST.json > REPORT.json

The module's docstring specifies the version-1 manifest and forecast fields. Prepare one manifest entry per completed search, including all its restart intervals. Normalize current tracker records by copying their `estimate` objects unchanged into a JSONL file, in timestamp order; take each interval from its recorded `start` and `end`. Read records through `track.checked`, require every interval's end, and use the configured model's original `roots`. Include SHA-256 hashes of the normalized forecasts, verdicts, models and source records. Paths resolve from the repository root. The evaluator verifies those hashes before scoring. An unfinished verdict graph cannot supply a completion result.

For older archives, convert only documented units and preserve the original timestamps and values. Unavailable total-work bands are `null`; they cannot be recovered by multiplying time quantiles by a rate. Historical band quantiles are explicit metadata, or `null` if unknown. `finished`, when available, must identify a verdict prefix whose accounted node count equals the forecast's `done`. Optional extra fields, including recorded model hashes and old elapsed-time coordinates, survive unchanged in the report. Candidate forecasts can use the same format, but must be generated from their historical prefixes without consulting the later verdicts that supply the outcome.

The report includes every observation and a separate summary for each search. Total-work and remaining-work errors have the same signed difference but different multiplicative denominators. Time errors use active wall seconds: overlapping runs count once and restart gaps do not count. The rate comparison is against future accounted work per active second, which includes work already spent inside unreported tasks. Recorded termination can include tracking and cleanup; it is not an independently measured final-node time. Exact terminal observations stay in the report but are excluded from forecast summaries. Undefined ratios are `null`. Band hits and widths describe these correlated observations; they are not independent calibration trials.

The first replay's source normalization recipe, manifest and report are in `scratch/eta-replay-20261114/` on dreeves's machine. It covers folded 480:13 and unrestricted 288:10; the latter retains 365 observations with both work and time measurements, and has no saved total-work bands. The evaluator itself needs only Python's standard library. Its quals are [../quals/quals_eta_replay.py](../quals/quals_eta_replay.py).

## Watching

- [watch.py](watch.py): copies the searches' records into [../pagedata/progress.js](../pagedata/progress.js), the data of the section "Search progress": every search the same fields. After the live searches it adds the earlier ones, from [../pagedata/progress-earlier.json](../pagedata/progress-earlier.json). It holds no model and no list of searches. The watcher to run:

      nohup nice -n 15 python3 -B searchwatch/watch.py --watch >> runs/watch.log 2>&1 &

  It looks every minute and rewrites the data file when an entry changed. One runs at a time: `runs/watch.lock` holds its pid, and `kill` of that pid stops it. Restart it after editing watch.py or track.py.
- [cpu.py](cpu.py): samples the machine's CPU use, for the section's CPU charts, into `runs/cpu/`: `python3 -B searchwatch/cpu.py --watch`.

## Before 2026-11-11

Until then the watcher surveyed each kind of search with code of its own. Nothing runs it as a watcher any more. Of its boxes, the 26 searches that ran an hour or more are on the page in the new form; the records of that time are in `runs/archive-20261111/`. The code stays as a library: [../searches/pruning288/pruning288.py](../searches/pruning288/pruning288.py) reads its journal through it, and [shepherd.py](shepherd.py) and [../searches/fanout_672/fanout_lease.py](../searches/fanout_672/fanout_lease.py) take two helpers from it.

- [progress.py](progress.py), with [sweep288_progress.py](sweep288_progress.py) and [search592_progress.py](search592_progress.py): the old watcher and its two wrappers.
- [run_modules.py](run_modules.py): loads a run's own solver modules beside the repository's, so that a run made by older code can still be read.
- [stages.json](stages.json): the stages that follow each search before its result can be recorded, and what each costs.

## Scheduling

- [bandit.py](bandit.py) chooses one target length and order for all workers. Each black cell of Figure 1 has a worth in points. A find earns 10 for each gold ring it moves or settles on either figure, 1 for each cell it colors in the opening view and 0.1 for each cell it colors beyond that view. An arm is a cell and a window of the tilted search. Its estimated time to a find comes from 121 logged search settings and the hours already spent searching without a find.

  When all previous pulls have ended, the grinder chooses the arm with the most expected points per core-hour for the whole batch. It estimates core-hours from the elapsed time each single-threaded worker logs. Each worker searches with a different seed at the same window and gets the same time limit. The score charges setup for each worker and counts a find once. A verified witness stops the other pulls whose target it settles. Otherwise the last seed finishes its slice before the next batch is chosen.

      python3 -B searchwatch/bandit.py list
      nohup nice -n 5 python3 -B searchwatch/bandit.py grind SLOTS >> runs/bandit/grind.log 2>&1 &

  The `list` command prints the active grinder's report from `scratch/bandit.md`. Each row gives one cell's best window, the number of workers currently searching that cell and the proposed search hours per worker for a new batch. The daily probability uses the Mac's measured 6.5 available cores. With the grinder stopped, `list` scores one worker using the latest records.

  Sending SIGTERM to the grinder's PID lets its workers finish their slices. A new grinder reads their records and waits for all of them, even when earlier runs were split across targets. Verified finds go in `runs/bandit/finds.jsonl`. The grinder also estimates each run's time to a find, conditional on a sequence existing.
- [arms.jsonl](arms.jsonl): the arms, a line each, read at every look, so a line added is in the list at once. [reach.py](reach.py) makes one: `reach.py N M W` prints the line of the cell N:M at window W from one setup of the search, with nothing searched.
- [shepherd.py](shepherd.py): keeps the registered searches running: it launches one that can be launched, and stops searches when the disk runs low. It never deletes anything and never launches a search that was stopped. All four of its searches are stopped now, so it launches nothing.
- [shepherd.log](shepherd.log) and [shepherd.err](shepherd.err): its log of each change of a search's status, and what it wrote to standard error.

Each module's docstring defines its terms.
