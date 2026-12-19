---
name: setup
description: Set up the AgentGraph pinned project overview in Codex Desktop, or repair an existing dashboard pin. 仅在用户想配置或置顶项目进度入口时使用。
---

Use the local AgentGraph graph_read tool with view "overview", without a workspace path. Use only the returned loopback URL, with no project ID. Do not scan project files, copy project names into the conversation, or create tasks. If disabled, stop. If the local service cannot start, explain the actual error.

The panel is a pinned conversation, not a custom navigation button. Creating it starts one Codex turn. Never create a conversation without an explicit request from the user. For onboarding without that request, show the verified overview link and ask whether to create and pin a dedicated dashboard conversation.

For an explicit "创建并置顶 AgentGraph 项目进度看板" request:
1. Confirm that the Codex app tools list_threads, create_thread, move_thread_to_sidebar_section and open_in_codex are available. If not, provide the overview URL, explain the missing desktop capability, and do not claim it is pinned.
2. Use list_threads. Reuse a local Codex entry with the exact title "AgentGraph · 项目进度" in pinnedThreads or recent threads when it is an AgentGraph dashboard. Never repurpose a different conversation. If ambiguous, ask before creating another.
3. If absent, create_thread once with that title in a local projectless environment. Use a short prompt in the user's language asking for only a single clickable Markdown link to the returned URL labelled 打开项目总览, without tools or extra work. Include no system-specific paths, task details or application data. Wait for completion using wait_threads. Follow the tool's required response format.
4. Use move_thread_to_sidebar_section with sectionId "pinned", the hostId and threadId from Codex. Verify the thread ID in list_threads.pinnedThreads. Preserve all other pins.
5. Queue the overview in the dedicated dashboard thread using open_in_codex with its threadId, placement "right" and target {type:"browser",url:<verified URL>}. If queued, say the panel was requested. Never report that a queued panel has rendered. Tell the user to click the pinned entry, select a project, and use the app Back button to return. If the tab is closed, use the conversation's overview link. If the board is stale or the service is unavailable, use graph_read view overview again after the plugin is enabled.
