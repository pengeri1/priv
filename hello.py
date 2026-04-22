import os
import random
import subprocess
from datetime import datetime, timedelta

FORCE_WIPE_DATES = {(2026, 4, 22)}  # April 8th always wiped

# ----------------------------
# Input Helpers
# ----------------------------
def get_repo_path():
    while True:
        user_input = input("Enter path to your git repo (default current dir): ").strip()
        path = user_input if user_input else "."
        if os.path.isdir(path):
            if os.path.isdir(os.path.join(path, ".git")):
                return path
            else:
                print("❌ Not a git repository.")
        else:
            print("❌ Directory does not exist.")

def get_filename():
    user_input = input("Enter filename to modify (default data.txt): ").strip()
    return user_input if user_input else "data.txt"

# ----------------------------
# Randomization Helpers
# ----------------------------
def random_time_on_day(day, now):
    """Return a random datetime within a day, capped at 'now' if it's today."""
    start = day
    end = day + timedelta(days=1)
    if day.date() == now.date():
        end = now
    delta_seconds = int((end - start).total_seconds())
    if delta_seconds <= 0:
        return now
    # Bias toward morning/evening using weighted time buckets
    bucket = random.choices(
        ["morning", "afternoon", "evening", "night"],
        weights=[30, 25, 30, 15]
    )[0]
    bucket_ranges = {
        "morning":   (6 * 3600,  11 * 3600),
        "afternoon": (11 * 3600, 17 * 3600),
        "evening":   (17 * 3600, 22 * 3600),
        "night":     (22 * 3600, delta_seconds),
    }
    lo, hi = bucket_ranges[bucket]
    hi = min(hi, delta_seconds - 1)
    lo = min(lo, hi)
    offset = random.randint(lo, hi)
    candidate = start + timedelta(seconds=offset)
    # Never exceed 'now'
    return min(candidate, now - timedelta(seconds=1))

def pick_commit_count():
    """
    Weighted commit count: heavily skewed low, with occasional burst days.
    Returns 0–6.
    """
    return random.choices(
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        weights=[10, 25, 22, 16, 10, 7, 4, 3, 2, 1]
    )[0]

def should_wipe_day():
    """
    1-in-3 base wipe chance, but the threshold itself is fuzzy (±10%)
    so some runs feel luckier or unluckier than others.
    """
    threshold = random.uniform(0.27, 0.40)  # ~30% ± fuzz
    return random.random() < threshold

# ----------------------------
# Core Logic
# ----------------------------
def make_commit(repo_path, filename, commit_date, message="graph-greener!"):
    filepath = os.path.join(repo_path, filename)
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    with open(filepath, "a") as f:
        f.write(f"Commit at {commit_date.isoformat()}\n")
    env = os.environ.copy()
    date_str = commit_date.strftime("%Y-%m-%dT%H:%M:%S")
    env["GIT_AUTHOR_DATE"] = date_str
    env["GIT_COMMITTER_DATE"] = date_str
    subprocess.run(["git", "add", filepath], cwd=repo_path, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=repo_path, env=env, check=True)

def generate_april_commits(repo_path, filename):
    now = datetime.now()
    start_date = datetime(2026, 3, 18)
    april_end = datetime(2026, 3, 19)
    end_date = min(april_end, now)

    if end_date < start_date:
        print("⚠️ Current date is before April 2026. Nothing to do.")
        return

    print(f"\n🌱 Generating commits from {start_date.date()} to {end_date.date()}\n")

    current_day = start_date
    commit_count = 0
    wiped_days = 0
    forced_wipes = 0

    while current_day <= end_date:
        day_label = current_day.strftime('%Y-%m-%d')
        day_key = (current_day.year, current_day.month, current_day.day)

        # Hard wipe for specific dates
        if day_key in FORCE_WIPE_DATES:
            print(f"{day_label} → 🔒 force-wiped (April 8th)")
            forced_wipes += 1
            current_day += timedelta(days=1)
            continue

        # Randomized wipe roll (~1-in-3)
        if should_wipe_day():
            print(f"{day_label} → 🗑️  wiped")
            wiped_days += 1
            current_day += timedelta(days=1)
            continue

        commits_today = pick_commit_count()
        if commits_today == 0:
            print(f"{day_label} → no commits")
        else:
            times = sorted([random_time_on_day(current_day, now) for _ in range(commits_today)])
            for commit_date in times:
                commit_count += 1
                print(f"  [{commit_count}] {commit_date.strftime('%Y-%m-%d %H:%M:%S')}")
                make_commit(repo_path, filename, commit_date)

        current_day += timedelta(days=1)

    print(f"\n✅ {commit_count} commits created.")
    print(f"🗑️  {wiped_days} day(s) randomly wiped.")
    print(f"🔒 {forced_wipes} day(s) force-wiped (hardcoded).\n")

# ----------------------------
# Push
# ----------------------------
def push_changes(repo_path):
    print("🚀 Pushing to remote...\n")
    try:
        subprocess.run(["git", "push"], cwd=repo_path, check=True)
    except subprocess.CalledProcessError:
        print("⚠️ Standard push failed, trying with upstream...")
        subprocess.run(["git", "push", "-u", "origin", "main"], cwd=repo_path)

# ----------------------------
# Main
# ----------------------------
def main():
    print("=" * 60)
    print("🌱 GitHub Graph Generator (April 2026, Randomized)")
    print("=" * 60)
    repo_path = get_repo_path()
    filename = get_filename()
    generate_april_commits(repo_path, filename)
    push_changes(repo_path)
    print("\n🎉 Done! Check your GitHub graph shortly.")

if __name__ == "__main__":
    main()