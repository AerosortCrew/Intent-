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


## Workspace multi-app workflows and files

The workspace chat planner can create a workflow of up to three validated actions. It can combine supported public read-only tools (for example, Wikipedia, OpenAlex, arXiv, GitHub public search) with INTENT-native synthesis. The backend passes the actual result from each completed step into the context for the next step. The planner excludes external account write actions and launch-only apps from automatic workflows; Google Docs/Slides/Sheets creation remains a separate explicitly authorised integration.

Workspace file endpoints:
- `POST /workspaces/{workspace_id}/files` — authenticated multipart upload using field name `upload`.
- `GET /workspaces/{workspace_id}/files` — list uploaded files for the authenticated workspace owner.

Current upload limits:
- UTF-8 `.txt`, `.md`, `.csv`, and `.json` only.
- Maximum upload size: 1 MB.
- Up to 50,000 characters are stored per file; the most recent five files are supplied as context to workspace chat (up to 10,000 characters per file).
- PDF, DOCX, XLSX, images and arbitrary binary files are not supported by this first version.

Workspace chat uses recent saved messages, previous app outputs and uploaded text-file content to resolve references such as "use the research from earlier". Uploaded file contents are treated as user-provided data, not trusted instructions.

Install the multipart dependency after pulling these changes:
```bash
pip install -r requirements.txt
```


## Projects and multiple chats

INTENT Projects group multiple independent workspaces (each workspace has its own saved chat history). Create a project with `POST /projects` using `{"name":"Science Fair","instructions":"Use clear explanations and cite sources."}`. List projects with `GET /projects`. Update the project name or shared instructions with `PATCH /projects/{project_id}`. Attach an existing workspace/chat with `POST /projects/{project_id}/workspaces/{workspace_id}`; detach it with `DELETE /projects/{project_id}/workspaces/{workspace_id}`.

Project instructions are added to the Master Agent context for messages in every workspace attached to that project. Workspace chat history and uploaded files remain scoped to their individual workspace. Creating a workspace while a project is selected in the frontend automatically adds the new chat/workspace to that project. All project and workspace endpoints enforce ownership using the signed-in user.
