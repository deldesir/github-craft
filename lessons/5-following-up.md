# Level 5: Following up

Two weeks after the Renew button merged, a teacher writes on the old issue: "Is this fixed? My students still can't renew." The issue is closed, so from Nadia's side the work is done. From the teacher's side nothing happened at all, because the fix is merged but not yet installed on the school's machine, and nobody said so. The teacher has started to wonder whether anyone reads the issues.

Projects earn trust in the small moments after the work, not in the work itself. The habit that earns it is simple: when something lands, the people waiting on it hear about it, the same day, in a few lines.

## Closing the loop

When a pull request merges, go to each issue and pull request that was waiting on it and leave a short comment. Say what resolved it, with a link like `#15`. Say what is still open, if anything. Say how it reaches the people who need it: in the next release, after the next update, already live. Three sentences are plenty. Before you write "fixed", check that what merged really does what you are about to promise.

When you close an issue by hand, without a pull request, always say why. The **Close issue** button has choices: **Close as completed** when it is done, **Close as not planned** when you decided against it, **Close as duplicate** when another issue covers it. Then add one line of reason, so the next person does not reopen the same question. A closed issue with no word on it reads like a door shut in someone's face.

Two more habits keep the loop closed over weeks. Watch your own repositories and clear your notifications inbox regularly, answering or marking each thread done, so nothing waits on you without your knowing. And never leave a pull request open without a next step: merge it, close it, or comment what it waits for. A draft that has been quiet for two weeks deserves either a push or an honest closing note.

## Try it now

Go back to the issue your Level 4 pull request closed and write the follow-up comment: what resolved it (mention the pull request by its number), what is still open, and how it reaches people. Then close one other issue by hand with **Close as completed** or **Close as not planned**, and leave a comment that says why.

The coach ticks two moves: a comment on an issue that mentions a merged pull request, written after the merge, and an issue closed by hand with a comment written within a day of the closing.

## Compare

Pick one closed issue in a project you trust and read its last three comments. Most of the time you will find exactly this pattern: a link to what fixed it, a word on when people will see it, and a thank-you to whoever reported it. It costs a minute and it is the reason people keep reporting problems instead of quietly leaving.

## Going further

GitHub documents [closing an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/administering-issues/closing-an-issue) with each of its reasons, and [configuring notifications](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications) so that what waits on you reaches you and the rest stays quiet.

## Level 5 on one card

> **When it lands:** comment on each waiting item the same day.
> What resolved it (link), what is still open, how it reaches people.
> **Closed by hand?** Choose the reason and say why in one line.
