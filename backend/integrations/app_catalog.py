"""Central directory of applications available inside INTENT.

These entries are launch links, not claims of authenticated API integration.
Deeper integrations should be implemented separately and only with user consent.
"""

APP_CATALOG = [
    # Research
    {"id": "google-search", "name": "Google Search", "category": "Research", "url": "https://www.google.com/search", "connection": "Web link", "status": "Link available"},
    {"id": "wikipedia", "name": "Wikipedia", "category": "Research", "url": "https://www.wikipedia.org/", "connection": "Public search API connected to Master Agent (read-only)", "status": "Master Agent can search public articles; no user account connection"},
    {"id": "google-scholar", "name": "Google Scholar", "category": "Research", "url": "https://scholar.google.com/", "connection": "Web link", "status": "Link available"},
    {"id": "openalex", "name": "OpenAlex", "category": "Research", "url": "https://openalex.org/", "connection": "Free public scholarly works API connected to Master Agent (read-only)", "status": "Master Agent can search academic works; no user account connection"},
    {"id": "arxiv", "name": "arXiv", "category": "Research", "url": "https://arxiv.org/", "connection": "Public API connected to Master Agent (read-only)", "status": "Master Agent can search public preprints; no user account connection"},
    {"id": "crossref", "name": "Crossref", "category": "Research", "url": "https://www.crossref.org/", "connection": "Public REST API connected to Master Agent (read-only)", "status": "Master Agent can search publication metadata; no user account connection"},

    # Ideas and AI
    {"id": "chatgpt", "name": "ChatGPT", "category": "Ideas & AI", "url": "https://chatgpt.com/", "connection": "Web link / API where separately configured", "status": "Link available"},
    {"id": "claude", "name": "Claude", "category": "Ideas & AI", "url": "https://claude.ai/", "connection": "Web link / API where separately configured", "status": "Link available"},
    {"id": "google-gemini", "name": "Google Gemini", "category": "Ideas & AI", "url": "https://gemini.google.com/", "connection": "Web link / API where separately configured", "status": "Link available"},

    # Presentations
    {"id": "powerpoint", "name": "Microsoft PowerPoint", "category": "Presentations", "url": "https://www.microsoft365.com/launch/powerpoint", "connection": "Microsoft Graph API", "status": "Link available; API integration planned"},
    {"id": "google-slides", "name": "Google Slides", "category": "Presentations", "url": "https://slides.google.com/", "connection": "Google Slides API via user OAuth", "status": "Master Agent can create presentations after Google account authorisation"},
    {"id": "google-sheets", "name": "Google Sheets", "category": "Data Analysis", "url": "https://sheets.google.com/", "connection": "Google Sheets API via user OAuth", "status": "Master Agent can create spreadsheets after Google account authorisation"},
    {"id": "gamma", "name": "Gamma", "category": "Presentations", "url": "https://gamma.app/", "connection": "Web link / supported integrations", "status": "Link available"},

    # Documentation (INTENT will provide its own knowledge-management workspace)
    {"id": "word", "name": "Microsoft Word", "category": "Documentation", "url": "https://www.microsoft365.com/launch/word", "connection": "Microsoft Graph API", "status": "Link available; API integration planned"},
    {"id": "excel", "name": "Microsoft Excel", "category": "Data Analysis", "url": "https://www.microsoft365.com/launch/excel", "connection": "Microsoft Graph API", "status": "Launch available; API integration planned"},
    {"id": "power-bi", "name": "Microsoft Power BI", "category": "Data Analysis", "url": "https://app.powerbi.com/", "connection": "Power BI REST API", "status": "Launch available; API integration planned"},
    {"id": "google-docs", "name": "Google Docs", "category": "Documentation", "url": "https://docs.google.com/", "connection": "Google Docs API via user OAuth", "status": "Master Agent can create documents after Google account authorisation"},

    # Programming
    {"id":"stack-exchange","name":"Stack Exchange","category":"Programming","url":"https://stackexchange.com/","connection":"Public Stack Exchange API connected to Master Agent (read-only)","status":"Master Agent can search public Stack Overflow questions"},
    {"id":"hacker-news","name":"Hacker News","category":"Programming","url":"https://news.ycombinator.com/","connection":"Public Algolia search API connected to Master Agent (read-only)","status":"Master Agent can search public technology stories"},
    {"id": "github", "name": "GitHub", "category": "Programming", "url": "https://github.com/", "connection": "Public GitHub REST API connected to Master Agent (read-only)", "status": "Master Agent can search public repositories, read public repository details and READMEs; private account actions are not connected"},
    {"id": "replit", "name": "Replit", "category": "Programming", "url": "https://replit.com/", "connection": "Web link / supported integrations", "status": "Link available"},
    {"id": "stackblitz", "name": "StackBlitz", "category": "Programming", "url": "https://stackblitz.com/", "connection": "Web link / supported integrations", "status": "Link available"},
    {"id": "emergent", "name": "Emergent", "category": "Programming", "url": "https://emergent.sh/", "connection": "Web link", "status": "Link available"},

    # Creative
    {"id": "canva", "name": "Canva", "category": "Creative", "url": "https://www.canva.com/", "connection": "Web link / supported Canva integrations", "status": "Link available"},
    {"id": "adobe-express", "name": "Adobe Express", "category": "Creative", "url": "https://www.adobe.com/express/", "connection": "Web link / supported integrations", "status": "Link available"},
    {"id":"wikimedia-commons","name":"Wikimedia Commons","category":"Creative","url":"https://commons.wikimedia.org/","connection":"Public media search API connected to Master Agent (read-only)","status":"Master Agent can find media; check licences and attribution"},
    {"id": "figma", "name": "Figma", "category": "Creative", "url": "https://www.figma.com/", "connection": "Figma API", "status": "Link available; API integration planned"},

    # Storage
    {"id": "google-drive", "name": "Google Drive", "category": "Storage", "url": "https://drive.google.com/", "connection": "Google Drive API via user OAuth", "status": "Master Agent can list app-authorised Drive files after Google account authorisation"},
    {"id": "dropbox", "name": "Dropbox", "category": "Storage", "url": "https://www.dropbox.com/", "connection": "Dropbox API / OAuth", "status": "Link available; API integration planned"},
    {"id": "onedrive", "name": "Microsoft OneDrive", "category": "Storage", "url": "https://onedrive.live.com/", "connection": "Microsoft Graph API", "status": "Link available; API integration planned"},

    # Communication
    {"id": "gmail", "name": "Gmail", "category": "Communication", "url": "https://mail.google.com/", "connection": "Gmail API / OAuth", "status": "Link available; API integration planned"},
    {"id": "slack", "name": "Slack", "category": "Communication", "url": "https://slack.com/", "connection": "Slack API / OAuth", "status": "Link available; API integration planned"},
    {"id": "microsoft-teams", "name": "Microsoft Teams", "category": "Communication", "url": "https://www.microsoft.com/microsoft-teams/", "connection": "Microsoft Graph API", "status": "Link available; API integration planned"},
    {"id": "tuta-mail", "name": "Tuta Mail", "category": "Communication", "url": "https://tuta.com/", "connection": "Web link", "status": "Link available; no public API integration configured"},

    # Learning
    {"id": "ncert-epathshala", "name": "NCERT / ePathshala", "category": "Learning", "url": "https://epathshala.nic.in/", "connection": "Educational resource links", "status": "Link available"},
    {"id": "open-library", "name": "Open Library", "category": "Learning", "url": "https://openlibrary.org/", "connection": "Public books search API connected to Master Agent (read-only)", "status": "Master Agent can search book catalogue; no user account connection"},
    {"id": "coursera", "name": "Coursera", "category": "Learning", "url": "https://www.coursera.org/", "connection": "Web link / supported integrations", "status": "Link available"},
    {"id":"internet-archive","name":"Internet Archive","category":"Learning","url":"https://archive.org/","connection":"Public catalogue API connected to Master Agent (read-only)","status":"Master Agent can search archive metadata; access varies"},
    {"id": "youtube", "name": "YouTube", "category": "Learning", "url": "https://www.youtube.com/", "connection": "Official YouTube Data API using a user-supplied API key", "status": "Master Agent can search public videos after YOUTUBE_API_KEY is configured"},
    {"id":"world-bank","name":"World Bank Data","category":"Data Analysis","url":"https://data.worldbank.org/","connection":"Public indicator catalogue API connected to Master Agent (read-only)","status":"Master Agent can find indicators; data values and charting are not implemented"},
]

APP_CATEGORIES = [
    "Research",
    "Ideas & AI",
    "Presentations",
    "Documentation",
    "Programming",
    "Creative",
    "Storage",
    "Communication",
    "Learning",
    "Data Analysis",
]
