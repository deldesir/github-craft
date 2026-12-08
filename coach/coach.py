#!/usr/bin/env python3
"""The coach: looks at a learner's copy of the course, ticks the moves of the current level,
closes a level once its moves are all done and opens the next one.

It runs on GitHub Actions with the workflow's own token (see .github/workflows/coach.yml) and
uses the `gh` command that the runners provide. The functions that decide whether a move is done
take plain data, so they can be tested without GitHub (see test_coach.py).
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse

LEVELS = {
    1: ("A good issue", "1-a-good-issue.md"),
    2: ("A tidy board", "2-a-tidy-board.md"),
    3: ("Work that belongs together", "3-work-that-belongs-together.md"),
    4: ("From issue to merge", "4-from-issue-to-merge.md"),
    5: ("Following up", "5-following-up.md"),
    6: ("Giving back", "6-giving-back.md"),
}
LESSON, PROGRESS = "lesson", "progress"
COACH_LOGINS = {"github-actions", "github-actions[bot]"}
PREFIX = re.compile(r"^[a-z]+(\([^)]*\))?!?:\s", re.I)
DONE_WHEN = re.compile(r"^\W*done when\b", re.I | re.M)
REF = re.compile(r"(?:^|[^\w/])#(\d+)\b|/pull/(\d+)\b")
TITLE = re.compile(r"^Level (\d+):")

DATA_QUERY = """
query($o: String!, $n: String!) { repository(owner: $o, name: $n) {
  isTemplate
  milestones(first: 30, states: [OPEN, CLOSED]) { nodes { title dueOn issues { totalCount } } }
  issues(first: 100, orderBy: {field: CREATED_AT, direction: ASC}) { nodes {
    id number title body state stateReason closedAt author { login }
    labels(first: 10) { nodes { name } } assignees(first: 1) { totalCount }
    subIssues { totalCount } blockedBy { totalCount }
    timelineItems(first: 50, itemTypes: [ADDED_TO_PROJECT_V2_EVENT, CLOSED_EVENT]) { nodes {
      __typename ... on ClosedEvent { createdAt actor { login } closer { __typename } } } }
    comments(last: 30) { nodes { body createdAt author { login } } } } }
  pullRequests(first: 50, orderBy: {field: CREATED_AT, direction: ASC}) { nodes {
    number title mergedAt author { login } headRef { name }
    closingIssuesReferences(first: 5) { totalCount }
    mergeCommit { parents(first: 2) { totalCount } }
    timelineItems(first: 5, itemTypes: [READY_FOR_REVIEW_EVENT]) { totalCount } } }
} }
"""


# ---------------------------------------------------------------- reading the data

def parse(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None


def login(node):
    return ((node or {}).get("author") or {}).get("login") or ""


def is_bot(name):
    return name in COACH_LOGINS or name.endswith("[bot]") or name == "dependabot"


def labels(issue):
    return {n["name"] for n in issue["labels"]["nodes"]}


def own_issues(data):
    """The learner's issues: everything but the coach's lesson and progress issues."""
    return [i for i in data["issues"] if not labels(i) & {LESSON, PROGRESS}]


def human_prs(data):
    return [p for p in data["pullRequests"] if not is_bot(login(p))]


def last_close(issue):
    events = [e for e in issue["timelineItems"]["nodes"] if e.get("__typename") == "ClosedEvent"]
    return events[-1] if events else None


# ---------------------------------------------------------------- the moves of each level

def title_ok(title):
    title = title.strip()
    return 8 <= len(title) <= 72 and len(title.split()) >= 2 and not PREFIX.match(title)


def level1(data):
    def moves(i):
        return [
            ("An issue whose title names the outcome: under 72 characters, no `feat:` style prefix", title_ok(i["title"])),
            ("A line in its body that starts with \"Done when\"", bool(DONE_WHEN.search(i.get("body") or ""))),
            ("At least one label on it", bool(i["labels"]["nodes"])),
            ("Someone assigned to it", i["assignees"]["totalCount"] > 0),
        ]
    return best([moves(i) for i in own_issues(data)], moves(EMPTY_ISSUE))


def level2(data):
    issues = own_issues(data)
    used = set().union(*(labels(i) for i in issues)) if issues else set()
    return [
        ("A milestone with a due date that holds at least one issue",
         any(m.get("dueOn") and m["issues"]["totalCount"] > 0 for m in data["milestones"])),
        ("At least two different labels used on your issues", len(used) >= 2),
        ("An issue added to a public project board",
         any(i["number"] in data.get("board_issues", set()) or
             any(e.get("__typename") == "AddedToProjectV2Event" for e in i["timelineItems"]["nodes"]) for i in issues)),
    ]


def level3(data):
    issues = own_issues(data)
    return [
        ("An issue with at least one sub-issue", any(i["subIssues"]["totalCount"] > 0 for i in issues)),
        ("An issue marked as blocked by another", any(i["blockedBy"]["totalCount"] > 0 for i in issues)),
    ]


def level4(data):
    def moves(p):
        merged = bool(p.get("mergedAt"))
        parents = ((p.get("mergeCommit") or {}).get("parents") or {}).get("totalCount", 0)
        return [
            ("A pull request opened as a draft, then marked ready for review", p["timelineItems"]["totalCount"] > 0),
            ("It closes an issue (`Closes #N` in its description)", p["closingIssuesReferences"]["totalCount"] > 0),
            ("It was merged with a merge commit", merged and parents == 2),
            ("Its branch was deleted after the merge", merged and p.get("headRef") is None),
        ]
    merged = [p for p in human_prs(data) if p.get("mergedAt")]
    return best([moves(p) for p in merged], [(text, False) for text, _ in moves(EMPTY_PR)])


def follow_up_comment(data):
    """True when a person commented on an issue, after a merge, mentioning the merged pull request."""
    merged = {p["number"]: parse(p["mergedAt"]) for p in data["pullRequests"] if p.get("mergedAt")}
    for issue in own_issues(data):
        for c in issue["comments"]["nodes"]:
            if is_bot(login(c)):
                continue
            for m in REF.finditer(c.get("body") or ""):
                n = int(m.group(1) or m.group(2))
                if n in merged and parse(c["createdAt"]) > merged[n]:
                    return True
    return False


def closed_by_hand_with_reason(issue):
    """True when the issue was closed by a person, not by a pull request, and a person commented within a day."""
    close = last_close(issue)
    if issue["state"] != "CLOSED" or not close or close.get("closer") or is_bot((close.get("actor") or {}).get("login", "")):
        return False
    closed = parse(close["createdAt"])
    return any(not is_bot(login(c)) and abs((parse(c["createdAt"]) - closed).total_seconds()) <= 86400
               for c in issue["comments"]["nodes"])


def level5(data):
    return [
        ("A comment on an issue that mentions a merged pull request, written after the merge", follow_up_comment(data)),
        ("An issue closed by hand, with a comment saying why", any(closed_by_hand_with_reason(i) for i in own_issues(data))),
    ]


def level6(data):
    return [
        ("An issue or a pull request you opened in someone else's public project", data.get("outside_contributions", 0) > 0),
        ("A fork of yours that is not behind its original", data.get("forks_level", False)),
    ]


CHECKS = {1: level1, 2: level2, 3: level3, 4: level4, 5: level5, 6: level6}
EMPTY_ISSUE = {"title": "", "body": "", "labels": {"nodes": []}, "assignees": {"totalCount": 0}}
EMPTY_PR = {"timelineItems": {"totalCount": 0}, "closingIssuesReferences": {"totalCount": 0}}


def best(candidates, empty):
    """The candidate with the most moves done, or the empty one when there is none."""
    return max(candidates, key=lambda ms: sum(ok for _, ok in ms)) if candidates else empty


# ---------------------------------------------------------------- the coach's pages

def lesson_title(n):
    return f"Level {n}: {LEVELS[n][0]}"


def lesson_body(n, moves, base_url):
    ticks = "\n".join(f"- [{'x' if ok else ' '}] {text}" for text, ok in moves)
    return (f"Read the lesson: [{LEVELS[n][0]}]({base_url}/blob/main/lessons/{LEVELS[n][1]})\n\n"
            "Then make these moves anywhere in this repository. The coach ticks each box as it sees it done, "
            "and closes this issue when they are all ticked.\n\n"
            f"{ticks}\n\nComment `/check` here to have the coach look again.\n")


def words(date):
    return f"{date.day} {date:%B %Y}"


def progress_body(done):
    rows = "\n".join(f"| {n}. {LEVELS[n][0]} | {words(done[n]) if n in done else ''} |" for n in LEVELS)
    return ("The coach keeps this record. Each level gets the date it was done.\n\n"
            f"| Level | Done on |\n|---|---|\n{rows}\n")


def still_to_do(moves):
    left = [text for text, ok in moves if not ok]
    return "Still to do:\n\n" + "\n".join(f"- {t}" for t in left) if left else "Every move is done."


def lessons_by_level(data):
    out = {}
    for i in data["issues"]:
        m = TITLE.match(i["title"])
        if LESSON in labels(i) and m and int(m.group(1)) in LEVELS:
            out.setdefault(int(m.group(1)), i)
    return out


def closed_by_coach(issue):
    close = last_close(issue)
    return issue["state"] == "CLOSED" and bool(close) and (close.get("actor") or {}).get("login", "") in COACH_LOGINS


def done_levels(lessons):
    return {n: parse(i["closedAt"]) for n, i in lessons.items() if closed_by_coach(i)}


def next_level(done):
    return next((n for n in LEVELS if n not in done), None)


# ---------------------------------------------------------------- talking to GitHub

def gh(args, payload=None):
    r = subprocess.run(["gh", *args], input=json.dumps(payload) if payload is not None else None,
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def rest(method, path, payload=None):
    if payload is None:
        return gh(["api", "-X", method, path])
    return gh(["api", "-X", method, path, "--input", "-"], payload)


def fetch(repo):
    owner, name = repo.split("/")
    d = gh(["api", "graphql", "--input", "-"], {"query": DATA_QUERY, "variables": {"o": owner, "n": name}})["data"]["repository"]
    return {"isTemplate": d["isTemplate"], "milestones": d["milestones"]["nodes"],
            "issues": d["issues"]["nodes"], "pullRequests": d["pullRequests"]["nodes"]}


def outside_world(owner):
    """Contributions to other people's projects, and whether one of the owner's forks is level."""
    count = 0
    for kind in ("issue", "pr"):
        q = urllib.parse.quote(f"is:{kind} author:{owner} -user:{owner} is:public")
        count += (rest("GET", f"search/issues?q={q}&per_page=1") or {}).get("total_count", 0)
    level = False
    for r in (rest("GET", f"users/{owner}/repos?type=owner&per_page=100") or [])[:100]:
        if not r.get("fork"):
            continue
        full = rest("GET", f"repos/{owner}/{r['name']}")
        parent = full.get("parent")
        if not parent:
            continue
        try:
            cmp = rest("GET", f"repos/{parent['full_name']}/compare/"
                              f"{parent['default_branch']}...{owner}:{full['default_branch']}")
        except RuntimeError:
            continue
        if cmp.get("behind_by", 1) == 0:
            level = True
            break
    return count, level


def board_issues(repo, numbers=60):
    """Numbers of this repository's issues found on the owner's public boards.

    The workflow's token cannot list an owner's boards, but it can read a public board by its
    number, so the coach asks for boards 1 to 60 in one query and ignores the ones it cannot see.
    """
    owner = repo.split("/")[0]
    item = "items(first: 100) { nodes { content { ... on Issue { number repository { nameWithOwner } } } } }"
    fields = " ".join(f"p{k}: projectV2(number: {k}) {{ {item} }}" for k in range(1, numbers + 1))
    query = f"query($o: String!) {{ repositoryOwner(login: $o) {{ ... on ProjectV2Owner {{ {fields} }} }} }}"
    r = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", "-f", f"o={owner}"], capture_output=True, text=True)
    try:
        boards = (json.loads(r.stdout).get("data") or {}).get("repositoryOwner") or {}
    except ValueError:
        return set()
    found = set()
    for board in boards.values():
        for node in ((board or {}).get("items") or {}).get("nodes") or []:
            content = node.get("content") or {}
            if (content.get("repository") or {}).get("nameWithOwner") == repo:
                found.add(content["number"])
    return found


def ensure_labels(repo):
    for name, color, text in ((LESSON, "0e8a16", "A level of the course, opened by the coach"),
                              (PROGRESS, "5319e7", "The coach's record of finished levels")):
        try:
            rest("POST", f"repos/{repo}/labels", {"name": name, "color": color, "description": text})
        except RuntimeError:
            pass


def open_issue(repo, title, body, label):
    return rest("POST", f"repos/{repo}/issues", {"title": title, "body": body, "labels": [label]})


def comment(repo, number, text):
    rest("POST", f"repos/{repo}/issues/{number}/comments", {"body": text})


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    base_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{repo}"
    event_name = os.environ.get("GITHUB_EVENT_NAME", "")
    event = {}
    if os.environ.get("GITHUB_EVENT_PATH") and os.path.exists(os.environ["GITHUB_EVENT_PATH"]):
        event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    data = fetch(repo)
    if data["isTemplate"]:
        print("This is the course template itself; the coach runs in copies made from it.")
        return 0
    ensure_labels(repo)
    lessons = lessons_by_level(data)
    for n, issue in lessons.items():
        if issue["state"] == "CLOSED" and not closed_by_coach(issue):
            rest("PATCH", f"repos/{repo}/issues/{issue['number']}", {"state": "open"})
            comment(repo, issue["number"], "The coach closes a level once its moves are all done, so it reopened this one. "
                                          "Comment `/check` to see what is left.")
            issue["state"] = "OPEN"
    done = done_levels(lessons)
    progress = next((i for i in data["issues"] if PROGRESS in labels(i)), None)
    if progress is None:
        progress = open_issue(repo, "Progress", progress_body(done), PROGRESS)
        try:
            node = progress["node_id"]
            gh(["api", "graphql", "-f", "query=mutation($i: ID!) { pinIssue(input: {issueId: $i}) { issue { number } } }", "-f", f"i={node}"])
        except (RuntimeError, KeyError):
            pass
    asked = (event_name == "issue_comment" and (event.get("comment", {}).get("body") or "").strip().startswith("/check")
             and not is_bot((event.get("comment", {}).get("user") or {}).get("login", "")))
    asked_on = (event.get("issue") or {}).get("number")
    while True:
        level = next_level(done)
        if level is None:
            break
        if level == 2:
            data["board_issues"] = board_issues(repo)
        if level == 6:
            data["outside_contributions"], data["forks_level"] = outside_world(repo.split("/")[0])
        moves = CHECKS[level](data)
        body = lesson_body(level, moves, base_url)
        lesson = lessons.get(level)
        if lesson is None:
            created = open_issue(repo, lesson_title(level), body, LESSON)
            lesson = {"number": created["number"], "body": body, "state": "OPEN"}
            lessons[level] = lesson
        elif (lesson.get("body") or "") != body:
            rest("PATCH", f"repos/{repo}/issues/{lesson['number']}", {"body": body})
        if not all(ok for _, ok in moves):
            if asked and asked_on == lesson["number"]:
                comment(repo, lesson["number"], still_to_do(moves))
            break
        nxt = level + 1 if level < 6 else None
        closing = f"Level {level} done. " + (f"{lesson_title(nxt)} is open next." if nxt else
                                             "That was the last level: the whole course is yours now.")
        comment(repo, lesson["number"], closing)
        rest("PATCH", f"repos/{repo}/issues/{lesson['number']}", {"state": "closed", "state_reason": "completed"})
        done[level] = dt.datetime.now(dt.timezone.utc)
    if (progress.get("body") or "") != progress_body(done):
        rest("PATCH", f"repos/{repo}/issues/{progress['number']}", {"body": progress_body(done)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
