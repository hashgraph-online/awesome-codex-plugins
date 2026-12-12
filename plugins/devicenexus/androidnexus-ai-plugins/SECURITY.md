# Security policy

Report a vulnerability in AndroidNexus, its MCP server or this plugin to
support@androidnexus.ai with "Security" in the subject. Please include steps to reproduce and do not disclose it
publicly until we have responded. We acknowledge reports within two business days.

This repository holds manifests and skills only; it contains no credentials. Sign-in is
OAuth through the DeviceNexus identity service, and the MCP server enforces the signed-in
user's organization, role and the connection's granted permissions on every call.
