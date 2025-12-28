#!/usr/bin/env python3
#
import requests
import re
import time
from collections import defaultdict
from pathlib import Path

TARGET_YEAR = 2025

LANG_EXTENSIONS = {
    '.py': 'Python',
    '.ipynb': 'Python',  # Jupyter notebooks
    '.rs': 'Rust',
    '.js': 'JavaScript',
    '.ts': 'TypeScript',
    '.java': 'Java',
    '.cpp': 'C++',
    '.cc': 'C++',
    '.cxx': 'C++',
    '.c': 'C',
    '.go': 'Go',
    '.rb': 'Ruby',
    '.cs': 'C#',
    '.php': 'PHP',
    '.kt': 'Kotlin',
    '.kts': 'Kotlin',
    '.swift': 'Swift',
    '.scala': 'Scala',
    '.sc': 'Scala',
    '.hs': 'Haskell',
    '.ml': 'OCaml',
    '.fs': 'F#',
    '.fsx': 'F#',
    '.clj': 'Clojure',
    '.cljs': 'ClojureScript',
    '.ex': 'Elixir',
    '.exs': 'Elixir',
    '.erl': 'Erlang',
    '.nim': 'Nim',
    '.zig': 'Zig',
    '.jl': 'Julia',
    '.r': 'R',
    '.lua': 'Lua',
    '.pl': 'Perl',
    '.pm': 'Perl',
    '.rkt': 'Racket',
    '.dart': 'Dart',
    '.elm': 'Elm',
    '.sh': 'Shell',
    '.bash': 'Shell',
    '.zsh': 'Shell',
    '.v': 'V',
    '.d': 'D',
    '.groovy': 'Groovy',
    '.sql': 'SQL',
}

def search_repos(token, year=2025, max_repos=100):
    """Search for AoC repos by topic and stars."""
    url = "https://api.github.com/search/repositories"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

    repos = []
    per_page = 100
    page = 1

    while len(repos) < max_repos:
        params = {
            "q": f"topic:advent-of-code-{year}",
            "sort": "stars",
            "order": "desc",
            "per_page": per_page,
            "page": page
        }

        print(f"Fetching page {page}...")
        response = requests.get(url, headers=headers, params=params)

        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            print(response.json())
            break

        data = response.json()
        items = data.get("items", [])

        if not items:
            break

        repos.extend(items)

        if len(items) < per_page:
            break

        page += 1
        time.sleep(1)

    return repos[:max_repos]

def get_tree(token, owner, repo, branch="main"):
    """Get recursive file tree for a repo."""
    url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    params = {"recursive": "1"}

    response = requests.get(url, headers=headers, params=params)

    if response.status_code == 409:  # Empty repo
        return None

    if response.status_code == 404:
        # Try master branch
        url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/master"
        response = requests.get(url, headers=headers, params=params)

    if response.status_code != 200:
        return None

    return response.json().get("tree", [])

def extract_year_from_path(path):
    """Try to extract TARGET_YEAR from file path or filename."""
    year_str = str(TARGET_YEAR)
    year_short = year_str[2:]  # "25" for 2025

    # Directory-based patterns
    dir_patterns = [
        rf'/{year_str}/',           # /2025/day01.py
        rf'^{year_str}/',           # 2025/day01.py
        rf'/y{year_str}/',          # /y2025/day01.py
        rf'/year{year_str}/',       # /year2025/day01.py
        rf'/yr{year_str}/',         # /yr2025/day01.py
        rf'/aoc{year_str}/',        # /aoc2025/day01.py
        rf'/aoc_{year_str}/',       # /aoc_2025/day01.py
        rf'/advent{year_str}/',     # /advent2025/day01.py
        rf'/solutions/{year_str}/', # /solutions/2025/day01.py
        rf'/src/{year_str}/',       # /src/2025/day01.py
        rf'/year_{year_str}/',      # /year_2025/day01.py
        rf'/y{year_short}/',        # /y25/day01.py (short form)
    ]

    for pattern in dir_patterns:
        if re.search(pattern, path, re.IGNORECASE):
            return TARGET_YEAR

    # Filename-based patterns
    filename = path.split('/')[-1]
    filename_patterns = [
        rf'^{year_str}[_-]',        # 2025_day01.py, 2025-day01.py
        rf'[_-]{year_str}[_-]',     # day_2025_01.py, solution-2025-1.py
        rf'^day\d+_{year_str}',     # day01_2025.py
        rf'^d\d+_{year_str}',       # d01_2025.py
        rf'{year_str}day\d+',       # 2025day01.py
        rf'aoc{year_str}',          # aoc2025_01.py
    ]

    for pattern in filename_patterns:
        if re.search(pattern, filename, re.IGNORECASE):
            return TARGET_YEAR

    return None

def detect_language(path):
    """Detect language from file extension."""
    ext = Path(path).suffix.lower()
    return LANG_EXTENSIONS.get(ext)

def get_repo_language(token, owner, repo):
    """Get the primary language for entire repo from GitHub API."""
    url = f"https://api.github.com/repos/{owner}/{repo}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        return None

    lang = response.json().get("language")

    if lang == "Jupyter Notebook":
        return "Python"

    return lang

def analyze_repo(token, repo_data):
    """Analyze a single repo for TARGET_YEAR language usage. Returns single dominant language."""
    owner = repo_data["owner"]["login"]
    name = repo_data["name"]
    stars = repo_data["stargazers_count"]

    print(f"  Analyzing {owner}/{name} ({stars}⭐)...")

    tree = get_tree(token, owner, name)

    if tree is None:
        # Fallback to repo-wide language
        fallback_lang = get_repo_language(token, owner, name)
        if fallback_lang:
            return fallback_lang, f"Used repo language (tree failed)"
        return None, "Failed to fetch tree"

    language_bytes = defaultdict(int)
    total_year_bytes = 0

    for item in tree:
        if item["type"] != "blob":  # Skip directories
            continue

        path = item["path"]
        size = item.get("size", 0)

        # Check if file is in TARGET_YEAR directory
        year = extract_year_from_path(path)
        if year != TARGET_YEAR:
            continue

        # Detect language
        lang = detect_language(path)
        if lang:
            language_bytes[lang] += size
            total_year_bytes += size

    if total_year_bytes == 0:
        # Fallback to repo-wide language
        fallback_lang = get_repo_language(token, owner, name)
        if fallback_lang:
            return fallback_lang, f"Used repo language (no {TARGET_YEAR} dir found)"
        return None, f"No {TARGET_YEAR} code found"

    # Return dominant language (by bytes in TARGET_YEAR directory)
    dominant_lang = max(language_bytes.items(), key=lambda x: x[1])[0]
    return dominant_lang, None

def main():
    print(f"=== AoC {TARGET_YEAR} Language Scraper ===\n")

    # Get token
    token = input("Enter your GitHub token: ").strip()

    if not token:
        print("Error: Token required")
        return

    # Allow user to specify # repos
    num_repos_input = input("Number of repos to analyze (default 25): ").strip()
    num_repos = int(num_repos_input) if num_repos_input else 25

    print(f"\n1. Searching for top {num_repos} AoC {TARGET_YEAR} repos...")
    repos = search_repos(token, year=TARGET_YEAR, max_repos=num_repos)
    print(f"Found {len(repos)} repos\n")

    print("2. Analyzing repos...")
    language_counts = defaultdict(int)
    unknown_repos = []
    fallback_repos = []
    all_repos = []  # Track all successful repos with their languages
    successful_repos = 0

    for i, repo in enumerate(repos, 1):
        print(f"[{i}/{len(repos)}]", end=" ")

        language, info = analyze_repo(token, repo)

        if language is None:
            unknown_repos.append({
                "name": f"{repo['owner']['login']}/{repo['name']}",
                "reason": info,
                "stars": repo["stargazers_count"]
            })
        else:
            successful_repos += 1
            language_counts[language] += 1

            all_repos.append({
                "name": f"{repo['owner']['login']}/{repo['name']}",
                "language": language,
                "stars": repo["stargazers_count"],
                "is_fallback": info is not None
            })

            if info:  # This is a fallback case
                fallback_repos.append({
                    "name": f"{repo['owner']['login']}/{repo['name']}",
                    "language": language,
                    "reason": info,
                    "stars": repo["stargazers_count"]
                })

        time.sleep(0.5)  # Rate limit courtesy

    print("\n\n=== RESULTS ===\n")

    sorted_langs = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)

    print("Language Distribution (by repo count):")
    print("-" * 50)

    for lang, count in sorted_langs:
        percentage = (count / successful_repos) * 100
        print(f"{lang:20s} {count:3d} repos ({percentage:5.1f}%)")

    print(f"\nTotal analyzed: {successful_repos}/{len(repos)} repos")

    # Add repo-language mapping section
    print(f"\n=== REPO → LANGUAGE MAPPING ({successful_repos} repos) ===")
    print("-" * 70)
    for repo_info in sorted(all_repos, key=lambda x: x["stars"], reverse=True):
        fallback_marker = " [FALLBACK]" if repo_info["is_fallback"] else ""
        print(f"{repo_info['name']:45s} → {repo_info['language']:15s}{fallback_marker}")

    if fallback_repos:
        print(f"\n=== FALLBACK TO REPO LANGUAGE ({len(fallback_repos)} repos) ===")
        print("-" * 70)
        for repo_info in sorted(fallback_repos, key=lambda x: x["stars"], reverse=True)[:20]:
            print(f"{repo_info['name']:40s} ({repo_info['stars']}⭐) → {repo_info['language']:15s} - {repo_info['reason']}")
        if len(fallback_repos) > 20:
            print(f"... and {len(fallback_repos) - 20} more")

    if unknown_repos:
        print(f"\n=== UNKNOWN/FAILED ({len(unknown_repos)} repos) ===")
        print("-" * 70)
        for repo_info in sorted(unknown_repos, key=lambda x: x["stars"], reverse=True)[:20]:
            print(f"{repo_info['name']:40s} ({repo_info['stars']}⭐) - {repo_info['reason']}")
        if len(unknown_repos) > 20:
            print(f"... and {len(unknown_repos) - 20} more")

if __name__ == "__main__":
    main()
