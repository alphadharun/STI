import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

SKILL_REPO_KEYWORDS: Dict[str, List[str]] = {
    "app development": ["app", "mobile", "android", "ios", "flutter", "react-native", "react native", "kotlin", "swift", "expo", "dart", "apk"],
    "web development": ["web", "website", "html", "css", "javascript", "typescript", "react", "nextjs", "vue", "angular", "django", "flask", "fastapi", "node", "fullstack"],
    "react": ["react", "reactjs", "nextjs", "vite", "jsx", "tsx"],
    "fastapi": ["fastapi", "uvicorn", "starlette", "pydantic"],
    "python": ["python", "django", "flask", "fastapi", "pandas", "numpy", "pytorch", "tensorflow", "scikit"],
    "java": ["java", "spring", "springboot", "maven", "gradle"],
    "c++": ["c++", "cpp", "cmake", "qt"],
    "typescript": ["typescript", "ts", "tsx", "nextjs", "angular"],
    "artificial intelligence": ["ai", "artificial-intelligence", "llm", "gpt", "agent", "nlp", "computer-vision", "deep-learning", "neural", "rag"],
    "machine learning": ["ml", "machine-learning", "scikit", "xgboost", "tensorflow", "pytorch", "keras", "regression", "classification"],
    "data science": ["data", "analytics", "pandas", "numpy", "jupyter", "notebook", "visualization", "tableau", "eda"],
    "database management": ["sql", "postgres", "postgresql", "mysql", "mongodb", "sqlite", "redis", "prisma", "database", "db"],
    "cybersecurity": ["security", "cyber", "ctf", "pentest", "infosec", "owasp", "siem", "vulnerability", "firewall", "malware"],
    "ethical hacking": ["hacking", "pentest", "ctf", "exploit", "burp", "nmap", "kali", "owasp", "security"],
    "web exploitation": ["ctf", "xss", "sqli", "ssrf", "owasp", "web-exploit", "burp", "security"],
    "cryptography": ["crypto", "cryptography", "cipher", "rsa", "aes", "encryption", "ctf"],
    "reverse engineering": ["reverse", "ghidra", "radare", "binary", "disassembly", "ctf", "assembly"],
    "digital forensics": ["forensics", "wireshark", "pcap", "volatility", "memory", "ctf"],
    "cloud computing": ["cloud", "aws", "azure", "gcp", "terraform", "serverless", "lambda", "s3"],
    "devops": ["devops", "docker", "kubernetes", "k8s", "ci", "cd", "github-actions", "jenkins", "ansible", "terraform"],
    "networking": ["network", "networking", "tcp", "udp", "socket", "http", "wireshark", "vpn", "dns", "packet"],
    "robotics": ["robot", "robotics", "ros", "arduino", "servo", "motor", "slam", "autonomous"],
    "iot": ["iot", "esp32", "esp8266", "arduino", "raspberry", "sensor", "mqtt", "embedded"],
    "ui/ux": ["ui", "ux", "figma", "design", "wireframe", "prototype", "tailwind", "css", "design-system"],
}


def extract_github_target(github_url_or_user: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (username, repo_name_or_None)."""
    raw = (github_url_or_user or "").strip()
    if not raw:
        return None, None
    if "github.com" in raw.lower():
        if not raw.startswith("http"):
            raw = "https://" + raw
        parsed = urlparse(raw)
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2:
            user, repo = parts[0].strip(), parts[1].strip().removesuffix(".git")
            if re.match(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$", user):
                return user, repo
        elif len(parts) == 1:
            user = parts[0].strip()
            if re.match(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$", user):
                return user, None
        return None, None
    if re.match(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$", raw):
        return raw, None
    return None, None


def extract_github_username(github_url_or_user: str) -> Optional[str]:
    user, _ = extract_github_target(github_url_or_user)
    return user


def _keywords_for_skill(skill_name: str) -> List[str]:
    low = (skill_name or "").strip().lower()
    if low in SKILL_REPO_KEYWORDS:
        return SKILL_REPO_KEYWORDS[low]
    # Fallback: use tokens from skill name itself
    return [t for t in re.split(r"[\s/\-_]+", low) if len(t) >= 2]


def match_repos_to_skill(skill_name: str, repos: List[Dict]) -> Tuple[bool, List[Dict]]:
    """Pure matching function (easy to unit test without network)."""
    keywords = _keywords_for_skill(skill_name)
    matched: List[Dict] = []

    for repo in repos:
        if repo.get("fork"):
            continue
        name = (repo.get("name") or "").lower()
        desc = (repo.get("description") or "").lower()
        lang = (repo.get("language") or "").lower()
        topics = [str(t).lower() for t in (repo.get("topics") or [])]

        haystack = " ".join([name, desc, lang, " ".join(topics)])
        tokens = set(re.split(r"[^a-z0-9\+\#]+", haystack))

        hits = []
        for kw in keywords:
            if " " in kw or "-" in kw:
                if kw in haystack:
                    hits.append(kw)
            elif kw in tokens or (len(kw) >= 4 and kw in name):
                hits.append(kw)

        if hits:
            matched.append({
                "name": repo.get("name"),
                "html_url": repo.get("html_url"),
                "language": repo.get("language"),
                "description": repo.get("description"),
                "matched_keywords": sorted(set(hits))[:5],
            })

    return len(matched) > 0, matched


def verify_skill_via_github(skill_name: str, github_url_or_user: str) -> Dict:
    username, specific_repo = extract_github_target(github_url_or_user)
    if not username:
        return {
            "verified": False,
            "error": "Invalid GitHub URL or username. Use https://github.com/username or https://github.com/username/repo.",
            "matched_repos": [],
            "primary_repo_url": None,
            "username": None,
        }

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "STI-Platform-Skill-Verifier"}
    try:
        with httpx.Client(timeout=10.0, headers=headers) as client:
            if specific_repo:
                # Deep human-like inspection of the exact repository provided
                repo_resp = client.get(f"https://api.github.com/repos/{username}/{specific_repo}")
                if repo_resp.status_code == 404:
                    return {"verified": False, "error": f"Repository '{username}/{specific_repo}' was not found.", "matched_repos": [], "primary_repo_url": None, "username": username}
                if repo_resp.status_code == 403:
                    return {"verified": False, "error": "GitHub API rate limit reached. Try again later.", "matched_repos": [], "primary_repo_url": None, "username": username}
                if repo_resp.status_code != 200:
                    return {"verified": False, "error": f"GitHub API returned status {repo_resp.status_code}.", "matched_repos": [], "primary_repo_url": None, "username": username}

                repo_obj = repo_resp.json()
                # Also fetch languages & root files to inspect like a human reviewer
                lang_resp = client.get(f"https://api.github.com/repos/{username}/{specific_repo}/languages")
                langs = list(lang_resp.json().keys()) if lang_resp.status_code == 200 and isinstance(lang_resp.json(), dict) else []
                tree_resp = client.get(f"https://api.github.com/repos/{username}/{specific_repo}/contents")
                files = [f.get("name", "") for f in tree_resp.json()] if tree_resp.status_code == 200 and isinstance(tree_resp.json(), list) else []

                # Augment description with inspected languages & root filenames for accurate matching
                enriched = dict(repo_obj)
                enriched["description"] = f"{repo_obj.get('description') or ''} {' '.join(langs)} {' '.join(files)}"
                repos = [enriched]
            else:
                resp = client.get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
                if resp.status_code == 404:
                    return {"verified": False, "error": f"GitHub user '{username}' was not found.", "matched_repos": [], "primary_repo_url": None, "username": username}
                if resp.status_code == 403:
                    return {"verified": False, "error": "GitHub API rate limit reached. Try again later.", "matched_repos": [], "primary_repo_url": None, "username": username}
                if resp.status_code != 200:
                    return {"verified": False, "error": f"GitHub API returned status {resp.status_code}.", "matched_repos": [], "primary_repo_url": None, "username": username}
                repos = resp.json() if isinstance(resp.json(), list) else []
    except Exception as exc:
        return {
            "verified": False,
            "error": f"Could not reach GitHub API: {exc}",
            "matched_repos": [],
            "primary_repo_url": None,
            "username": username,
        }

    ok, matched = match_repos_to_skill(skill_name, repos)
    if ok:
        repo_names = ", ".join(r["name"] for r in matched[:3])
        return {
            "verified": True,
            "username": username,
            "matched_repos": matched[:5],
            "primary_repo_url": matched[0]["html_url"],
            "summary": f"Auto-verified via GitHub (@{username}). Inspected & matched: {repo_names}.",
        }
    target_desc = f"{username}/{specific_repo}" if specific_repo else f"@{username}"
    return {
        "verified": False,
        "username": username,
        "matched_repos": [],
        "primary_repo_url": None,
        "summary": f"Inspected {target_desc}, but found no project matching '{skill_name}'. Add a relevant repo or request faculty review.",
    }
