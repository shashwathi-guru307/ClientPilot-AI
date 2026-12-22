# System Architecture
React dashboard -> FastAPI -> JWT/roles -> agent orchestrator
(classification -> retrieval -> investigation -> resolution -> action) ->
mock logistics/order/notification integrations, policy knowledge base,
MongoDB Atlas (or in-memory demo store), audit/monitoring.
Sensitive actions branch to the Human Approval Centre before execution.
Every workflow gets an `execution_id`; each agent step is timed and logged.
See the Mermaid diagram in the root README.
