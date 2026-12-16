**4 Dec: all four Claude scheduled tasks are PAUSED (owner's decision). Their jobs now run as free-AI GitHub Actions: ai-writer (6x a day), ai-news (23:41 IST), ops-monitor (05:23 IST), weekly-review (Sunday 06:41 IST). Code: factory/ai_router.py, ai_writer.py, ai_news.py, ops_monitor.py, weekly_review.py. These .md files are kept as the rulebook the free-AI prompts follow.**

# Scheduled Claude tasks (source of truth)

Each scheduled task's prompt is only a short starter: it saves the ops key, clones this repo and says "follow ops/scheduled_tasks/<task>.md". To change what a task does, edit its file here; no need to touch the scheduled task itself.

| Task | File | When (IST) |
|---|---|---|
| Daily backup refill | refill.md | 00:17, 04:17, 08:17, 12:17, 16:17, 19:17 (about 60 scripts a run) |
| Monitor | monitor.md | 05:23 daily |
| News and opportunity watch | news.md | 23:41 daily |
| Weekly growth review | weekly.md | Sunday 06:41 |

Resume rule: every task commits as it goes and records progress (refill: bank/REFILL_PROGRESS.md; news: bank/NEWS_LOG.md; weekly: bank/INSIGHTS.md). A run that is cut off by a usage limit is continued by the next run, not restarted.

Backup account: if the main Claude account hits its usage limit, the same four tasks can be created on another Claude account with the starter prompt below (the owner keeps the ops key separately; it is never stored in this repo). Pause the backup tasks once the main account resets. Running both at once is safe (progress files and git rebase stop double work) but wastes usage.

Starter prompt (replace TASK and the key):
    Setup (do this first, silently): run   umask 077; printf %s '<OPS KEY>' > ~/.rl_ops_key   . Never print, log or commit the key.
    Then attach the GitHub repo shaazamaanshaji1-eng/digitalkada-reels with push access, clone it, git pull, and read ops/scheduled_tasks/TASK.md. Follow it exactly: it is the full instruction for this run.
