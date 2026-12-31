"""The shop's order list, used by both the check and the performance workload."""


def open_orders(database):
    rows = database.execute("SELECT id FROM orders WHERE paid = 0 ORDER BY id")
    return [row[0] for row in rows]
