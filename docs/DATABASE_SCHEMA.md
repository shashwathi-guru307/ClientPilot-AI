# Database Schema
Collections (MongoDB Atlas when `MONGODB_URI` is set; identical seeded in-memory store otherwise):
- users: user_id, name, email (indexed), password_hash (bcrypt), role, created_at
- customers: customer_id, name, email, phone, created_at
- orders: order_id, customer_id (indexed), product, order_date, payment_status, delivery_status, tracking_id, amount
- tickets: ticket_id, customer_id, subject, description, category, priority, status (indexed), assigned_agent, resolution, created_at, updated_at
- approvals: approval_id, ticket_id, requested_action, requested_by, approval_status, approved_by, created_at
- executions: execution_id, ticket_id, agent_name, execution_status, execution_duration_ms, error_details, created_at
- audit_logs: log_id, user_id, action, resource, timestamp, execution_id (indexed)
- documents: document_id, title, source, content
- notifications: notification_id, customer_id, message, channel, status, created_at
