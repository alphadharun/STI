from app.ai.github_verifier import extract_github_username, match_repos_to_skill


def test_extract_github_username():
    assert extract_github_username("https://github.com/octocat") == "octocat"
    assert extract_github_username("https://github.com/octocat/hello-world") == "octocat"
    assert extract_github_username("github.com/aarav-nair") == "aarav-nair"
    assert extract_github_username("my-handle") == "my-handle"
    assert extract_github_username("") is None


def test_match_app_development_repo():
    repos = [
        {
            "name": "campus-tracker-flutter",
            "html_url": "https://github.com/u/campus-tracker-flutter",
            "language": "Dart",
            "description": "Mobile attendance app built with Flutter",
            "topics": ["android", "flutter"],
            "fork": False,
        },
        {
            "name": "notes",
            "html_url": "https://github.com/u/notes",
            "language": None,
            "description": "personal markdown notes",
            "topics": [],
            "fork": False,
        },
    ]
    ok, matched = match_repos_to_skill("App Development", repos)
    assert ok is True
    assert matched[0]["name"] == "campus-tracker-flutter"


def test_no_match_returns_false():
    repos = [
        {
            "name": "recipe-blog",
            "html_url": "https://github.com/u/recipe-blog",
            "language": "HTML",
            "description": "cooking recipes collection",
            "topics": [],
            "fork": False,
        }
    ]
    ok, matched = match_repos_to_skill("App Development", repos)
    assert ok is False
    assert matched == []
