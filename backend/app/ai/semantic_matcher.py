import re
from typing import Dict, List, Set

# Domain synonym graph to support explainable semantic matching without heavy GPU dependencies.
# Can be extended with Sentence Transformers embeddings in production deployments.
SEMANTIC_CLUSTERS: Dict[str, Set[str]] = {
    "ctf": {"ctf", "capture the flag", "cybersecurity", "ethical hacking", "web exploitation", "cryptography", "reverse engineering", "forensics", "network security", "infosec", "penetration testing", "pentest", "security"},
    "cybersecurity": {"cybersecurity", "ctf", "ethical hacking", "security", "network security", "digital forensics", "cryptography", "soc", "siem", "vulnerability", "owasp", "kali"},
    "hackathon": {"hackathon", "hack", "prototype", "full stack", "web development", "app development", "innovation", "product", "mvp", "sprint", "coding"},
    "ai": {"ai", "artificial intelligence", "machine learning", "ml", "deep learning", "nlp", "computer vision", "pytorch", "tensorflow", "data science", "llm", "scikit-learn"},
    "web": {"web development", "react", "typescript", "javascript", "frontend", "backend", "fastapi", "node", "html", "css", "full stack", "nextjs", "tailwind"},
    "data": {"data science", "analytics", "pandas", "numpy", "sql", "machine learning", "visualization", "powerbi", "tableau", "statistics"},
    "cloud": {"cloud computing", "aws", "azure", "gcp", "docker", "kubernetes", "devops", "ci/cd", "terraform", "linux"},
    "robotics": {"robotics", "iot", "arduino", "raspberry pi", "embedded", "hardware design", "sensors", "ros", "microcontroller"},
    "design": {"ui/ux", "figma", "design", "wireframing", "prototyping", "product design", "user research"},
    "mobile": {"app development", "flutter", "react native", "android", "ios", "kotlin", "swift", "mobile"},
    "sports": {"cricket", "football", "volleyball", "basketball", "badminton", "chess", "athletics", "sports", "tournament"},
    "arts": {"dance", "singing", "music", "drama", "theatre", "photography", "drawing", "painting", "cultural events"},
    "communication": {"debate", "public speaking", "essay writing", "creative writing", "presentation", "communication", "leadership", "pitching"},
    "leadership": {"leadership", "event management", "entrepreneurship", "volunteering", "nss", "ncc", "social service", "teamwork"},
}


def tokenize(text: str) -> Set[str]:
    if not text:
        return set()
    cleaned = re.sub(r"[^a-z0-9\+\#/\s-]", " ", text.lower())
    tokens = {t.strip() for t in cleaned.split() if len(t.strip()) >= 2}
    return tokens


def expand_terms(terms: List[str]) -> Set[str]:
    normalized = {t.strip().lower() for t in terms if t and t.strip()}
    expanded = set(normalized)
    for term in list(normalized):
        for _cluster, members in SEMANTIC_CLUSTERS.items():
            if term in members or any(m in term for m in members if len(m) > 3):
                expanded.update(members)
    return expanded


def semantic_overlap_score(source_terms: List[str], target_terms: List[str]) -> float:
    if not target_terms:
        return 0.5
    src_norm = {t.strip().lower() for t in source_terms if t and t.strip()}
    tgt_norm = {t.strip().lower() for t in target_terms if t and t.strip()}
    if not src_norm:
        return 0.0

    src_expanded = expand_terms(list(src_norm))
    exact_hits = len(src_norm & tgt_norm)
    semantic_hits = len((src_expanded & tgt_norm) - src_norm)
    weighted = exact_hits * 1.0 + semantic_hits * 0.55
    return min(1.0, weighted / max(1, len(tgt_norm)))
