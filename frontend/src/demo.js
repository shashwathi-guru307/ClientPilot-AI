export const demoTickets = [
  {ticket_id:"TKT-1001",customer_id:"cust-1002",subject:"Headphones arrived damaged",description:"One earbud is not working.",category:"product_damage",priority:"high",status:"in_progress",resolution:""},
  {ticket_id:"TKT-1002",customer_id:"cust-1003",subject:"Payment debited, order not confirmed",description:"Money debited for ORD-1003.",category:"payment_issue",priority:"critical",status:"open",resolution:""},
  {ticket_id:"TKT-1003",customer_id:"cust-1001",subject:"Laptop delivery delayed",description:"Order ORD-1001 not arrived after five days.",category:"order_delay",priority:"high",status:"resolved",resolution:"Tracking shared with revised delivery date."},
];
export const demoCustomers = [
  {customer_id:"cust-1001",name:"Priya Sharma",email:"priya@example.com",phone:"+91-9000000001"},
  {customer_id:"cust-1002",name:"Arun Kumar",email:"arun@example.com",phone:"+91-9000000002"},
  {customer_id:"cust-1003",name:"Meena Rao",email:"meena@example.com",phone:"+91-9000000003"},
];
export const demoDocs = [
  {document_id:"doc-delivery",title:"Delivery Delay Policy",source:"delivery-policy.txt"},
  {document_id:"doc-refund",title:"Refund Policy",source:"refund-policy.txt"},
  {document_id:"doc-payment",title:"Payment Issue Policy",source:"payment-policy.txt"},
];
export function demoResolve(complaint) {
  const refund = /refund|money back/i.test(complaint);
  const payment = /debited|payment|charged/i.test(complaint);
  const category = refund ? "refund_request" : payment ? "payment_issue" : "order_delay";
  const needsApproval = refund || payment;
  return {
    execution_id: "EXE-DEMO", live: false,
    classification: {category, intent: category.replaceAll("_"," "), priority: needsApproval ? "high" : "medium",
      confidence: 0.88, provider: "demo-fallback", entities: {order_id: (complaint.match(/ORD-\d+/i)||["ORD-1001"])[0].toUpperCase()}},
    policies: [{title:"Delivery Delay Policy",source:"delivery-policy.txt",excerpt:"If an order is delayed beyond the promised date, share live tracking and the revised delivery date.",score:12.4}],
    investigation: {customer_found:true, order_verified:true,
      order:{order_id:"ORD-1001",product:"Laptop",delivery_status:"in_transit_delayed",payment_status:"paid"},
      tracking:{status:"in_transit_delayed",expected_delivery:"2026-12-24",history:["Packed","Shipped","Delayed at regional hub"]}},
    resolution: {resolution: needsApproval
        ? "Your request is recorded. This needs human approval before any refund is processed, per policy."
        : "Your order is delayed in transit. Revised delivery date: 2026-12-24. We are sorry for the delay.",
      recommended_action: needsApproval ? "prepare_refund" : "notify_customer",
      confidence: 0.9, requires_approval: needsApproval, policy_sources:["delivery-policy.txt"]},
    ticket: {ticket_id:"TKT-DEMO", status: needsApproval ? "pending_approval" : "resolved"},
    steps: ["Classification Agent","Retrieval Agent","Investigation Agent","Resolution Agent","Action Agent"]
      .map(agent => ({agent, status:"success"})),
  };
}
