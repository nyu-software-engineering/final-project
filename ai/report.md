# Digital Descent — AI Development Report

## 1. Setup

Our team used OpenAI Codex and Anthropic Claude Code as our primary AI coding agents throughout the development of Digital Descent. We chose these tools because of their ability to interact directly with our repository, understand existing code, propose implementation plans, debug issues, and execute automated tests. 

We used Codex through the Visual Studio Code terminal with the GPT-6.3-Astra model, alongside Claude Code with the Claude Opus 5.5 model. 

Before development, we configured our agents to comply with the course requirements, including permission restrictions, transcript recording hooks, and human approval for important Git operations. Although we used different AI tools, we maintained shared development conventions to ensure consistency, security, and accountability across the project.

## 2. Agents

We divided the responsibilities among our agents based on the different components of Digital Descent. Each team member supervised their own agent, allowing us to develop features simultaneously while maintaining individual accountability.

| Agent | Role | Model | Tools and Permissions | Definition File |
| --- | --- | --- | --- | --- |
| Codex (@berrizy) | Game visuals, animation, depth progression, homepage, gameplay instructions, and README documentation | GPT-6.3-Astra | Terminal access, workspace read/write access, restricted network access, automated testing, restricted access to sensitive files, and human approval for Git operations | [AGENTS.md](../AGENTS.md), [Configuration](../.codex/config.toml), [Course Rules](../.codex/rules/course.rules) |
| Codex (@sallyhegab) | Game sessions, leaderboard, player stats, and deployment | GPT-6.3-Astra | Terminal access, workspace read/write access, restricted network access, automated testing, restricted access to sensitive files, and human approval for Git operations | [AGENTS.md](../AGENTS.md), [Configuration](../.codex/config.toml), [Course Rules](../.codex/rules/course.rules) |
| Claude Code (@Leslie-Sampaney) | MongoDB connection setup and indexes, plus env.example and the local docker-compose.yml, standalone backend service with a /health endpoint, Dockerfiles for the backend and frontend, live database and container checks, restoring the decision log entries lost in merges | Claude Opus 5.5 | shell (Git Bash and PowerShell), file read and write in the workspace, Docker, and the built-in browser for reading GitHub pages; instructor transcript hooks active, and the course commit-msg hook enabled; my approval required before each commit, push and PR; no rebase or force-push, no access to .env or other secrets; no subagents | [AGENTS.md](../AGENTS.md), [Configuration](../.claude/settings.json) |
| Codex (@mosada2515) | Core game engine development, question catalog, rarity-based scoring, answer validation, progressive time limits, round management, win/loss conditions, and automated testing | GPT-6.2 | Terminal access, workspace read/write access, restricted network access, automated testing, restricted access to sensitive files, and human approval for Git operations | [AGENTS.md](../AGENTS.md), [Configuration](../.codex/config.toml), [Course Rules](../.codex/rules/course.rules) |
| Codex (@nonyembaezue) | Frontend development, backend integration, authentication, gameplay integration, database integration, testing and quality assurance, and merge conflict resolution | GPT-6.3-Astra | Terminal access, workspace read/write access, restricted network access, automated testing, restricted access to sensitive files, and human approval for Git operations | [AGENTS.md](../AGENTS.md), [Configuration](../.codex/config.toml), [Course Rules](../.codex/rules/course.rules) |

We chose this division of responsibilities to minimize overlapping changes, simplify collaboration, and allow each team member to focus on their assigned components. Each agent operated within its assigned scope while following shared development conventions, security restrictions, and testing requirements.

## 3. Workflow

## 4. Skills, Hooks, and Integrations

Throughout development, we used transcript recording hooks, configuration files, and automated testing tools to support our AI-assisted workflow. The course-provided hooks recorded our interactions with AI agents, ensuring transparency and accountability. We used agent instruction files to establish shared development guidelines and permission configurations to control agent access. Black and Pylint helped maintain Python code quality, while automated tests helped identify bugs and prevent regressions. We also used GitHub Actions and Docker to support continuous integration and deployment. Although configuring these tools required additional effort, they helped maintain consistency, improve collaboration, and make the development process more reliable.

## 5. Guardrails

We established shared guardrails to ensure that our agents followed the course requirements and operated securely. We used AGENTS.md and permission configurations to restrict access to sensitive files, prevent unauthorized Git operations, and preserve transcript recording hooks. We required human approval before committing and pushing changes, worked on separate feature branches, and checked transcripts for potential secrets. Our agents were also instructed to treat external content as untrusted to protect against prompt injection. One issue occurred when a pull request was accidentally opened against the professor's repository instead of our team repository. We closed the incorrect pull request and corrected its destination. This demonstrated the importance of human supervision and verifying repository details, even when security restrictions were already in place.

## 6. Key Decisions

Throughout the development of Digital Descent, we documented important technical and design decisions in our [Decision Log](./decisions.md). Some of our key decisions included using a retro computer terminal aesthetic, dividing the game into four depth environments, connecting depth progression to the player's score, and introducing a golden cursor as a reward for earning maximum points. We also separated the frontend, backend, and database into distinct subsystems to support independent development and deployment. These decisions involved considering alternative approaches, reviewing agent suggestions, and selecting implementations that aligned with our project's goals, technical requirements, and intended user experience.

## 7. Supervision in Practice

### Case 1: Refining the Game Visuals

During the initial development of the game visuals, Codex implemented the cursor, scrolling environments, and depth progression. After manually testing the game, we identified several areas that needed improvement, including the cursor size, unnecessary decorative elements, and animation smoothness. We instructed the agent to reduce the cursor size, remove the chevrons, and make the golden cursor reward permanent after earning 100 points. The updated implementation was verified through automated tests and manual browser testing.

Evidence: [Pull Request #2](https://github.com/software-students-fall2026/final-project-team-project-5/pull/2)

### Case 2: Improving Descent Speed

During gameplay testing, we noticed that the descent animation was too slow and negatively affected the game's pacing. We instructed Codex to increase the descent speed by 50% while preserving smooth acceleration, deceleration, and readable milestone notifications. We manually tested the updated animation to ensure that the gameplay felt faster and more engaging.

Evidence: [Pull Request #8](https://github.com/software-students-fall2026/final-project-team-project-5/pull/8)

### Case 3: Improving the Homepage and Navigation

After reviewing the initial homepage implementation, we identified opportunities to improve navigation and the gameplay interface. We instructed Codex to replace the gameplay instructions button with a smaller question mark icon and introduce a confirmation message before returning to the homepage during an active game. We manually verified these changes to ensure that players could navigate the application without accidentally abandoning their progress.

Evidence: [Pull Request #9](https://github.com/software-students-fall2026/final-project-team-project-5/pull/9)

## 8. Evaluation

Overall, AI agents helped us develop features, debug issues, generate tests, and maintain code quality. We used automated testing, Black, and Pylint to evaluate the reliability and consistency of the generated code. During frontend development, the agents reported up to 100% measured Python test coverage, although manual testing was still necessary to evaluate visual design, animation, and gameplay functionality. Some implementations required multiple revisions before meeting our expectations, demonstrating the importance of human supervision. While AI accelerated certain development tasks, reviewing generated code, correcting mistakes, and coordinating changes still required significant human effort.

**ADD EVIDENCE 

## 9. Insights

Throughout this project, we learned that AI agents can significantly assist with software development, but their effectiveness depends on clear instructions, human supervision, and thorough verification. One of the most surprising aspects was how quickly agents could implement complex features while still requiring corrections for seemingly simple details. We found that providing detailed prompts and reviewing implementation plans before approving changes helped reduce unnecessary revisions. If we were to approach a similar project again, we would establish clearer integration requirements earlier, test components together more frequently, and maintain consistent documentation throughout development. Our advice to future teams would be to treat AI as a collaborative development tool rather than relying on it entirely, while remaining actively involved in technical decisions, testing, and code reviews.

## 10. Individual Reflections

### Selma Nahas (@berrizy)

My main responsibilities in Digital Descent were developing the game's visual identity, animated environments, depth progression, homepage, gameplay instructions, and README documentation. Throughout the project, I supervised Codex by providing detailed prompts, reviewing implementation plans, and manually testing the results. I often requested multiple revisions to ensure that the visual elements and gameplay experience matched my original vision. This experience taught me the importance of communicating clear expectations, questioning AI generated decisions, and verifying implementations rather than assuming they were correct. I also gained a better understanding of Git workflows, security restrictions, automated testing, and collaborative software development. One of my biggest takeaways was that AI can make development more efficient, but human creativity, judgment, and supervision remain essential to producing a successful final product.


### Sally Hegab (@sallyhegab)

My main responsibilities in Digital Descent were implementing game session persistence, the leaderboard, player statistics, game history, and working on deployment to DigitalOcean. I used Codex throughout development and supervised its work by providing instructions, reviewing changes, and independently testing the implementations.
One of the biggest things I learned was the importance of breaking tasks into smaller steps. Initially, I found myself going back and forth with the agent more than necessary, but over time, I learned to give clearer instructions and make technical decisions before asking the agent to implement them. For example, when developing the player statistics page, I reviewed and approved the design before allowing the agent to connect it to the backend. 
I also learned that passing automated tests does not necessarily mean everything works as intended. I independently tested database operations using MongoDB and verified the frontend functionality in my browser. Although using AI helped speed up development, I still needed to understand the code, identify unnecessary complexity, and make sure the implementation met our requirements.
Overall, this project taught me that working with AI agents requires active supervision rather than simply delegating tasks. In future projects, I would establish clearer instructions and technical expectations earlier to reduce unnecessary rework and make the development process more efficient.

### Leslie Sampaney (@Leslie-Sampaney)

Supervising agents was definitely a different process compared to traditional development. I had anticipated it feeling more detached and hands off, but it actually ended up being the opposite. While the agents took the code writing responsibilities, I was able to focus on how everything connects together and how we should structure our project. Overall this was a very eye opening experience on the advantages and limitations of AI development.

### Mikihiro Osada (@mosada2515)
 It was quite a different thing working with AI agents compared to my experience in software development. At first I believed that the majority of my tasks would be just prompting the agents but I found out that giving good instructions and checking the code and integration with the game engine were also very important. In general I learned that although AI can help a lot in speeding up development process one should have knowledge about the code and its integration

### Belle Mbaezue (@nonyembaezue)

I worked on frontend development, backend integration, authentication, gameplay integration, and testing. My supervision included approving implementation plans, restricting agent permissions, and reviewing generated code. There were challenges with resolving overlapping backend implementations with Leslie, handling sandbox restrictions, and maintaining agent transcripts. Human verification was required when independently testing MongoDB functionality and manually testing gameplay in Chrome. I learned the importance of clear instructions, incremental development, independent verification, and communication between teammates using different agents. In the future, I would improve the project by establishing clearer subsystem boundaries and API contracts earlier to prevent overlapping implementations.
