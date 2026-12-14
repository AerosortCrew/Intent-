# INTENT integrations

This document separates real app actions from launch-only handoffs. A catalogue entry or website link does not mean INTENT can read or change that app's data.

## Workspace chat

Each workspace now has a persistent chat history. The chat sends the latest message together with the workspace goal and up to the 11 most recent prior messages to the Master Agent for tool routing. The Master Agent executes one implemented action per message and returns the result in the conversation. INTENT-native generation actions are available for code, creative briefs, data analysis, documents, learning materials, message drafts, and presentation outlines. Multi-app chains, automatic cross-app content transfer, and conversational free-form answers are not yet implemented; unsupported actions are reported honestly.

## INTENT-native chat capabilities

The workspace chat can also generate code, design briefs, data analysis from user-supplied data, document drafts, learning materials, communication drafts, and presentation outlines directly in INTENT. These are AI-generated chat artefacts, not external application API actions. INTENT does not claim to create a Canva/Figma design, deploy code, send a message, or write content into a third-party app unless a separate authorised integration supports that action.

## Master Agent actions currently implemented

| Application | Action | Access |
|---|---|---|
| Wikipedia | Search public articles | Public, read-only |
| GitHub | Search repositories; read public repository details; read public README files | Public, read-only |
| OpenAlex | Search scholarly works | Public, read-only |
| arXiv | Search papers | Public, read-only |
| Crossref | Search publication metadata | Public, read-only |
| Stack Exchange | Search public technical questions | Public, read-only |
| Hacker News | Search public stories | Public, read-only |
| Internet Archive | Search archive catalogue | Public, read-only |
| Wikimedia Commons | Search media | Public, read-only |
| World Bank Data | Search indicator definitions | Public, read-only |
| Open Library | Search books | Public, read-only |
| Google Drive | List files available to INTENT | Google OAuth |
| Google Docs | Create a document | Google OAuth |
| Google Slides | Create a presentation | Google OAuth |
| Google Sheets | Create a spreadsheet, optionally populate rows | Google OAuth |
| YouTube | Search public videos | YouTube API key |

## Required configuration

### Google Workspace

The existing Google OAuth setup uses these Codespaces secrets:

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`
- `INTENT_TOKEN_ENCRYPTION_KEY`

Enable the Google Drive API, Google Docs API, Google Slides API, and Google Sheets API in the Google Cloud project. The current OAuth scope is `drive.file`; it is deliberately limited to files created by or explicitly opened with INTENT, not unrestricted access to the entire Drive.

### YouTube

Add `YOUTUBE_API_KEY` as a Codespaces secret and enable YouTube Data API v3 in the associated Google Cloud project. The API has a free daily quota, but search requests consume quota and can fail if the quota is exhausted.

## Launch-only applications

Applications without an implemented API action are exposed as `launch_app`. INTENT can open their website, but it does not transfer content, read private data, or make changes inside those apps.

Examples include Replit, StackBlitz, Emergent, Gamma, PowerPoint, Word, Canva, Adobe Express, Figma, Excel, Power BI, Dropbox, OneDrive, Gmail, Slack, Microsoft Teams, Tuta Mail, NCERT/ePathshala, and Coursera.

## Important limits

- API access may require the user to authorise an account or configure a key.
- Public search endpoints have rate limits and availability constraints.
- A successful launch only opens a website; it is not an integration.
- Private repositories, email, cloud files, messages, and documents must never be accessed without the relevant account authorisation.
- The app registry is not proof that an external provider connection has been tested. Test each action in the running Codespace before describing it as production-ready.
