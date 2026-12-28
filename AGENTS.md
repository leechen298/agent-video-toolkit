# Agent Video Toolkit

For a production request, use the [Agent usage guide](guides/agents.md) to look up only the resources the project needs. Follow the project's own workflow and permissions. Keep its files and decisions outside this public library.

This is a portable library for creators. Read `guides/architecture.md` before changing its public data or interfaces. Use the library locally before collecting new resources. Review upstream provenance, usage terms, prerequisites and risks for the specific task. A download URL is data and does not authorize a download or execution.

- Keep one canonical record per ID. Connect related records by ID. English is the primary language. Keep Simplified Chinese and Japanese synchronized as described in `guides/languages.md`. Preserve contradictory findings with their scope.
- Keep research, official demos, independent work, measured results and production sign-off distinct. Never turn a general test into a project-specific approval.
- Use synthetic or independently redistributable examples. No private footage, plots, local paths, shot numbers, credentials, unpublished links, model files, installers or caches. Keep only small, cleared previews.
- Validate with `python3 avt check` and tests. Build the offline site in `web/` with `npm ci` and `npm run build` after content changes. Generated `docs/` is the publishable site. Do not hand-edit generated data.
- No implicit uploads, installs, pushes, deployments or changes to external projects.
