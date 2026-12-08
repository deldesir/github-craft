import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import coach  # noqa: E402

T0 = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)


def at(hours):
    return (T0 + dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def issue(number=1, title="Readers can renew a book from the list", body="Done when the new date shows.",
          labels=("enhancement",), assignees=1, state="OPEN", events=(), comments=(), sub=0, blocked=0, closed_at=None):
    return {"number": number, "title": title, "body": body, "state": state, "closedAt": closed_at,
            "labels": {"nodes": [{"name": n} for n in labels]}, "assignees": {"totalCount": assignees},
            "subIssues": {"totalCount": sub}, "blockedBy": {"totalCount": blocked},
            "timelineItems": {"nodes": list(events)}, "comments": {"nodes": list(comments)}}


def closed(hours, by="learner", closer=None):
    return {"__typename": "ClosedEvent", "createdAt": at(hours), "actor": {"login": by}, "closer": closer}


def note(hours, body="Closing: covered elsewhere.", by="learner"):
    return {"body": body, "createdAt": at(hours), "author": {"login": by}}


def pr(number=5, merged=0, ready=1, closes=1, parents=2, head=None, author="learner"):
    return {"number": number, "mergedAt": at(merged) if merged is not None else None, "author": {"login": author},
            "headRef": head, "closingIssuesReferences": {"totalCount": closes},
            "mergeCommit": {"parents": {"totalCount": parents}} if merged is not None else None,
            "timelineItems": {"totalCount": ready}}


def data(issues=(), prs=(), milestones=()):
    return {"issues": list(issues), "pullRequests": list(prs), "milestones": list(milestones)}


def ticks(moves):
    return [ok for _, ok in moves]


class Level1(unittest.TestCase):
    def test_a_complete_issue_passes(self):
        self.assertEqual(ticks(coach.level1(data([issue()]))), [True] * 4)

    def test_nothing_yet_means_nothing_ticked(self):
        self.assertEqual(ticks(coach.level1(data())), [False] * 4)

    def test_a_conventional_prefix_or_a_long_title_fails_the_title(self):
        self.assertFalse(coach.title_ok("feat: renew books"))
        self.assertFalse(coach.title_ok("fix(list): overdue dates"))
        self.assertFalse(coach.title_ok("x" * 40 + " " + "y" * 40))
        self.assertTrue(coach.title_ok("Overdue list shows books returned yesterday"))

    def test_done_when_may_be_a_heading_or_bold(self):
        for body in ("### Done when\n\nIt shows.", "**Done when** it shows.", "Why: it helps.\n- Done when it shows."):
            self.assertTrue(coach.level1(data([issue(body=body)]))[1][1], body)
        self.assertFalse(coach.level1(data([issue(body="It is done when it shows.")]))[1][1])

    def test_the_best_issue_is_shown(self):
        weak = issue(1, title="bug", body="", labels=(), assignees=0)
        self.assertEqual(ticks(coach.level1(data([weak, issue(2)]))), [True] * 4)

    def test_lesson_issues_do_not_count(self):
        lesson = issue(labels=("lesson",))
        self.assertEqual(ticks(coach.level1(data([lesson]))), [False] * 4)


class Level2(unittest.TestCase):
    def test_all_three_moves(self):
        d = data([issue(1, labels=("bug",), events=[{"__typename": "AddedToProjectV2Event"}]), issue(2)],
                 milestones=[{"title": "Ready for exams", "dueOn": at(500), "issues": {"totalCount": 1}}])
        self.assertEqual(ticks(coach.level2(d)), [True, True, True])

    def test_an_issue_found_on_a_public_board_counts(self):
        self.assertTrue(coach.level2({**data([issue(3)]), "board_issues": {3}})[2][1])
        self.assertFalse(coach.level2({**data([issue(3)]), "board_issues": {7}})[2][1])

    def test_an_empty_milestone_or_one_without_a_date_does_not_count(self):
        d = data([issue()], milestones=[{"dueOn": None, "issues": {"totalCount": 3}}, {"dueOn": at(9), "issues": {"totalCount": 0}}])
        self.assertEqual(ticks(coach.level2(d)), [False, False, False])


class Level3(unittest.TestCase):
    def test_sub_issues_and_blocked_by(self):
        self.assertEqual(ticks(coach.level3(data([issue(1, sub=2), issue(2, blocked=1)]))), [True, True])
        self.assertEqual(ticks(coach.level3(data([issue()]))), [False, False])


class Level4(unittest.TestCase):
    def test_a_draft_merged_with_a_merge_commit_and_deleted_branch_passes(self):
        self.assertEqual(ticks(coach.level4(data(prs=[pr()]))), [True] * 4)

    def test_a_squash_merge_or_a_kept_branch_fails_those_moves(self):
        self.assertEqual(ticks(coach.level4(data(prs=[pr(parents=1, head={"name": "renew"})]))), [True, True, False, False])

    def test_open_or_bot_pull_requests_do_not_count(self):
        self.assertEqual(ticks(coach.level4(data(prs=[pr(merged=None), pr(author="dependabot[bot]")]))), [False] * 4)


class Level5(unittest.TestCase):
    def test_a_follow_up_after_the_merge_counts(self):
        d = data([issue(comments=[note(3, "Done in #5; it ships with the next update.")])], [pr(5, merged=1)])
        self.assertTrue(coach.level5(d)[0][1])

    def test_a_mention_before_the_merge_or_by_the_coach_does_not(self):
        d = data([issue(comments=[note(0, "Working on it in #5."), note(3, "See #5", by="github-actions")])], [pr(5, merged=1)])
        self.assertFalse(coach.level5(d)[0][1])

    def test_closed_by_hand_needs_a_comment_within_a_day(self):
        with_reason = issue(state="CLOSED", events=[closed(0)], comments=[note(1)])
        late = issue(state="CLOSED", events=[closed(0)], comments=[note(30)])
        by_pr = issue(state="CLOSED", events=[closed(0, closer={"__typename": "PullRequest"})], comments=[note(1)])
        self.assertTrue(coach.closed_by_hand_with_reason(with_reason))
        self.assertFalse(coach.closed_by_hand_with_reason(late))
        self.assertFalse(coach.closed_by_hand_with_reason(by_pr))


class Level6(unittest.TestCase):
    def test_outside_work_and_a_level_fork(self):
        self.assertEqual(ticks(coach.level6({"outside_contributions": 1, "forks_level": True})), [True, True])
        self.assertEqual(ticks(coach.level6({})), [False, False])


class Pages(unittest.TestCase):
    def test_lesson_body_ticks_and_links(self):
        body = coach.lesson_body(1, [("A", True), ("B", False)], "https://github.com/u/r")
        self.assertIn("- [x] A\n- [ ] B", body)
        self.assertIn("https://github.com/u/r/blob/main/lessons/1-a-good-issue.md", body)

    def test_progress_dates_in_words(self):
        body = coach.progress_body({1: T0})
        self.assertIn("| 1. A good issue | 1 December 2026 |", body)
        self.assertIn("| 2. A tidy board |  |", body)

    def test_still_to_do_lists_only_the_missing_moves(self):
        self.assertEqual(coach.still_to_do([("A", True), ("B", False)]), "Still to do:\n\n- B")


class Levels(unittest.TestCase):
    def test_only_a_lesson_closed_by_the_coach_is_done(self):
        by_coach = issue(1, "Level 1: A good issue", labels=("lesson",), state="CLOSED", closed_at=at(5),
                         events=[closed(5, by="github-actions")])
        by_learner = issue(2, "Level 2: A tidy board", labels=("lesson",), state="CLOSED", closed_at=at(6), events=[closed(6)])
        lessons = coach.lessons_by_level(data([by_coach, by_learner, issue(3, "Level 3: not a lesson")]))
        self.assertEqual(sorted(lessons), [1, 2])
        done = coach.done_levels(lessons)
        self.assertEqual(list(done), [1])
        self.assertEqual(coach.next_level(done), 2)

    def test_after_the_last_level_there_is_none(self):
        self.assertIsNone(coach.next_level({n: T0 for n in coach.LEVELS}))


if __name__ == "__main__":
    unittest.main()
