"""
GitHub Issues integration.

Support tickets raised by the assistant are created as GitHub issues in the
repository configured via GITHUB_REPO. Requires a personal access token with
"Issues: Read and write" permission on that repository.
"""
from github import Github

import config


def create_issue(name, email, summary, description):
    """
    Create a GitHub issue representing a support ticket.

    Returns a dict with the issue `number` and `url`.
    Raises RuntimeError if credentials are missing.
    """
    if not config.GITHUB_TOKEN or not config.GITHUB_REPO:
        raise RuntimeError(
            "GitHub is not configured. Set GITHUB_TOKEN and GITHUB_REPO in your .env file."
        )

    github = Github(config.GITHUB_TOKEN)
    repo = github.get_repo(config.GITHUB_REPO)

    body = (
        f"**Submitted by:** {name}\n"
        f"**Email:** {email}\n\n"
        f"---\n\n"
        f"{description}\n\n"
        f"---\n"
        f"_Ticket created automatically by the {config.COMPANY['name']} support assistant._"
    )

    issue = repo.create_issue(title=summary, body=body, labels=["support"])
    return {"number": issue.number, "url": issue.html_url}
