
from tickets import TicketManager

tickets = TicketManager()

customer_id = "CUST001"

ticket_id = tickets.create_ticket(
    customer_id,
    "Laptop Wi-Fi connection problem"
)

print("Ticket created:", ticket_id)

tickets.add_troubleshooting(
    customer_id,
    ticket_id,
    "Restarted the Wi-Fi router."
)

print("\nCustomer tickets:")

for ticket in tickets.get_tickets(customer_id):
    print(ticket)
