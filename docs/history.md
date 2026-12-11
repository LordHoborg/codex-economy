# Continue an existing conversation

Studio is local-first. The history dropdown groups conversations by **source / account label**. The account label is a name you choose (e.g. Personal or Work), not a login credential or proof of account ownership. The importer does not read authentication files.

## Codex

1. Run Studio on the machine that stores the original Codex sessions.
2. Open **Import existing conversations**. Enter a recognizable account label.
3. Choose **Codex files** to scan local session and archived-session JSONL logs, or choose **List via official Codex CLI** and import a specific thread using the installed app-server.
4. Choose the imported conversation from the dropdown. Verify its workspace path. Use **Save workspace** if the project has moved.
5. Continue the conversation using Free, Smart or Quality mode, with an appropriately trusted provider.

The local scanner supports the currently recognized rollout schema (session metadata plus visible message events or response items). This is a best-effort compatibility path, not a public stable storage API. The official list reads pages of up to 100 locally visible threads. Use the search field, Archived threads option and Load more button to browse the available pages. Older CLI versions may reject the read or ignore newer filters. The current-account filter does not guarantee isolation for legacy sessions lacking account metadata or API-key logins; verify the source and account label yourself before importing. The desktop scan now follows successive 60-file pages until the available local inventory is exhausted. It reports checked files, imported/refreshed snapshots, partial transcripts, native title-index entries and grouped skip reasons. Codex rollouts up to 256 MiB are streamed with bounded retained messages; oversized records are skipped and the import is marked partial. Enumeration is capped at 15,000 entries per root; the sidebar lists up to 3,000 local conversations. CLI scans remain single-page unless another offset is explicitly requested through the local API. Use a specific sessions directory for another host or profile. Concurrent changes to native files can change pagination order; rescan after they settle.

For local Codex imports, Studio reads the latest recognized title in session_index.jsonl and uses the first real user message only as a fallback. Known leading injected context wrappers are stripped; internal agent sessions and context-only logs are skipped. Existing imports can be repaired from Import history → Repair imported history without losing Studio messages, project notes, IDs or saved plans. If a linked original is missing, only recognized scaffolding in its cached copy is removed; empty invalid snapshots are hidden rather than deleted. This is best-effort compatibility with local formats, not a guarantee of exact native UI parity.

Only local history or threads exposed through the installed official CLI are available. Cloud-only conversations are not silently fetched. Copy/import an official export when available. Run Studio on the appropriate machine for remote projects; a local application cannot access a remote filesystem without a separate authorized connection.

## Claude Code

Choose **Claude Code files**. Studio reads supported JSONL sessions from ~/.claude/projects (or CLAUDE_CONFIG_DIR/projects). It skips tool calls/results, side-chain records and thinking blocks. The CLI must be installed and authenticated separately if you want native resume. Local CLI history is not the same as Claude.ai web-chat history.

## Claude web and ChatGPT web

Use the provider's official data export feature:
- Claude: https://support.claude.com/en/articles/9450526-export-your-claude-data
- ChatGPT: https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data

Extract the ZIP yourself and select a supported conversation JSON file using its local path. Choose Claude or ChatGPT as the source. ChatGPT import follows the active branch recorded in current_node; alternate branches are not imported. Claude import supports the chat_messages/sender/text or text-content schema. Attachments, images, artifacts, hidden reasoning, tool execution history and unsupported message types are not restored. Large exports may require individual numbered files or splitting offline. This preview accepts individual files up to 24 MiB; no ZIP extraction or account scraping is performed.

## Other providers

An API key generally grants inference access, not access to a consumer app's chat history. Export the history using that provider's supported mechanism, then use **Other** and a distinct account label (e.g. OpenRouter / Personal). The generic JSON format is a list of conversations:

```json
[
  {
    "id": "stable-id-001",
    "title": "Existing project",
    "messages": [
      {"role": "user", "content": "Implement the feature"},
      {"role": "assistant", "content": "Here is the plan"}
    ]
  }
]
```

Only user and assistant text is imported. A stable ID allows repeated imports to refresh the same source snapshot. Missing IDs are derived from contents, so changed exports without stable IDs may create another copy.

## Linked local history refresh (0.15)

Studio checks the selected linked transcript on startup, when its window regains focus, and every 12 seconds while the chat is visible and idle. When the local Codex transcript is unavailable, the official reader checks the linked thread roughly every 45–60 seconds. Neither read starts a model turn or writes native history. Compatible appended native messages are reconciled conservatively, and Studio-only turns and unsent drafts are retained. The conversation details menu displays sync status and offers manual refresh. Divergent or unavailable history is reported rather than silently merged. Existing format and retention limits apply.

The reverse direction is not automatic: external-model Studio replies are not guaranteed to appear in the original Codex/Claude UI. Official native resume, reviewed handoff and explicit Send via Codex remain available under their own permissions and quota. App Server model-context injection does not by itself establish visible transcript parity. Never edit original rollout files or native databases to imitate a native turn.

## Reviewed Studio context transfer (0.16)

From the chat details menu of a linked Codex conversation, preview the exact next batch of unsent Studio messages and approve it explicitly. Close other active native clients before the operation. Only Studio messages are included, in order, with model and role labels; imported history and project notes are not copied again. Batches contain up to 100 complete messages within a bounded text budget. Preview the next batch if more remain.

Studio checks the original idle thread, existing ChatGPT account, OpenAI provider and read-only shell policy, then calls the official `thread/inject_items` history-only RPC. The reference is labelled user-approved historical data, not a native model answer. It does not start inference or grant tool access. A local receipt records intent before submission and advances the cursor only after acknowledgement. If acknowledgement is lost or the method is rejected, the outcome is treated as uncertain and further transfer is blocked; inspect the original and use a separately reviewed manual handoff only if needed. No automatic resend, native file edit or database rewrite. Possible secrets are blocked, but the detector is incomplete.

After acknowledgement, a separate official history read attempts to locate the reference marker. Missing visibility does not mean injection failed. Model history persistence is documented by the App Server; visible desktop transcript parity is not guaranteed. The current native client version and real round trip must be verified locally. See [official App Server documentation](https://developers.openai.com/codex/app-server#inject-items-into-a-thread).

## What happens to new work?

Studio saves new turns, workspace paths, project notes and edit plans on your own machine. Changing models does not create a new chat. Reimporting the same source/account/session updates only its imported snapshot and retains Studio turns, notes and the chosen workspace. The imported block and Studio block remain visibly distinct; refreshing the native snapshot does not merge or chronologically interleave independent edits to both systems.

Select existing files, generate a plan, review the diff, and approve **Apply reviewed changes**. The changes affect the actual linked local project, not a synthetic new repository. Saved plans can be reopened after restarting Studio. If files changed since the plan was created, the hash guard rejects it; generate a new plan rather than forcing it.

## Resume in the original app

For a supported Codex or Claude Code import, choose **Open original in native CLI**. Studio displays the terminal command:

```sh
economy-studio native LOCAL_STUDIO_CONVERSATION_ID
```

For portable ZIP users, use python launch.py native LOCAL_STUDIO_CONVERSATION_ID instead.

This runs the official native resume command in the linked directory. It uses that provider's authentication, permissions, model configuration and available quota. There is also a bounded local **Copy handoff** so you can paste the latest Studio context into the resumed session. Free-model responses are not injected into another provider's original transcript. When you return to Studio, use Sync from original to refresh the linked native snapshot (a local file or official Codex read). Reimport if the file moved or the link is missing. On compatible Codex CLI versions, review the Studio-only handoff text and use Queue reviewed handoff in original Codex. This requires an explicitly authorized premium invocation, fresh quota above the reserve, and a linked native UUID. It uses the official codex queue command, not direct transcript edits. Queue acceptance does not prove execution. Do not retry an uncertain result before checking the original session. Claude Code uses the reviewed handoff and native resume. Command arguments may be visible to local processes; never include secrets. There is no bidirectional synchronization guarantee, and no automatic write to another application's database.

## Privacy and limits

- Imported transcripts can include proprietary code and credentials. Do not mark private conversations as public. Only explicitly trusted providers are eligible for private tasks.
- Studio sends a bounded context with recent turns, keyword-retrieved older turns and saved notes. Choose 8k/24k/100k character budgets; preview selection locally. Extended can shrink to balanced for smaller known context windows. Older details that lexical retrieval misses may need to be added to notes.
- The source reader stores text snapshots locally (up to 1,200 messages and approximately 1.2 million characters per imported conversation). Messages are individually bounded; some history may be truncated.
- Local database: CODEX_ECONOMY_HOME/conversations.sqlite3 (default ~/.codex-economy). Plans live in the plans subdirectory. These are not encrypted by Studio. Use OS account permissions and encrypted disk storage when needed. Never store this directory in a Git repository.
- Delete local conversation removes the local conversation and new messages, not the original provider transcript; saved plan files are retained for manual cleanup. Back up or delete local data according to your needs.
- These formats are tested against synthetic fixtures. Live compatibility depends on your installed CLI and export version.

## Native catalog reconciliation (0.9)

The local scan counts candidate files, distinct stable IDs, partial transcripts and the actual number of visible local conversations separately. The read-only native catalog combines session_index.jsonl and the newest compatible state_*.sqlite threads table. A unique state row explicitly linking a path within the selected session roots can supply its stable thread ID, title and project. Multiple files for one ID are not separate conversations. Older duplicates do not overwrite newer local snapshots during a scan. Newer completed-message lifecycle events are recognized when they cover existing retained user turns; mirrored streams are never concatenated. For catalog IDs not imported from a rollout, Studio attempts bounded read-only recovery from the compatible thread_history_*.sqlite thread_items table (visible userMessage/agentMessage only). This is marked partial; fork lineage or unprojected messages may be missing. It is not a full implementation of Codex's internal history store.

Native catalog coverage lists indexed IDs without imported text separately. They are not empty chats. An explicit official CLI read may recover them, if supported. The original databases and logs are never rewritten. Repair only refreshes existing local copies; scan all discovers more. Older imported copies with obsolete IDs are kept rather than silently deleting or merging Studio work. Local account labels do not establish native account ownership. The sidebar, inventory and retained transcript bounds still apply.
