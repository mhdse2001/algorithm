import tkinter as tk
from tkinter import simpledialog, messagebox
import networkx as nx
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from queue import PriorityQueue
import time

G = nx.Graph()

pending_reservations = PriorityQueue()
reservation_counter = 0

def is_reachable_within_hops(graph, source, target, max_hops):
    try:
        length = nx.shortest_path_length(graph, source=source, target=target)
        return length <= max_hops
    except nx.NetworkXNoPath:
        return True

def check_3_hop_reachability():
    for source in G.nodes:
        for target in G.nodes:
            if source != target and nx.has_path(G, source, target):
                if not is_reachable_within_hops(G, source, target, 3):
                    return False
    return True

def add_university():
    uni_name = simpledialog.askstring("add university", "enter university name:")
    if uni_name:
        if uni_name in G.nodes:
            messagebox.showerror("error", "university already exists.")
            return
        G.add_node(uni_name)
        messagebox.showinfo("success", f"{uni_name} added.")

def add_route():
    if len(G.nodes) < 2:
        messagebox.showerror("error", "at least two universities needed.")
        return

    source = simpledialog.askstring("source", "from:")
    dest = simpledialog.askstring("destination", "to:")
    if source not in G.nodes or dest not in G.nodes or source == dest:
        messagebox.showerror("error", "invalid inputs.")
        return

    try:
        cost = int(simpledialog.askstring("cost", "enter cost:"))
        time = int(simpledialog.askstring("time", "enter time:"))
        capacity = int(simpledialog.askstring("capacity", "enter bus capacity:"))
    except:
        messagebox.showerror("error", "invalid input.")
        return

    G.add_edge(source, dest, cost=cost, time=time, capacity=capacity, current_capacity=capacity)

    if not check_3_hop_reachability():
        G.remove_edge(source, dest)
        messagebox.showerror("error", "can not add(violate the 3-hop rule)")
    else:
        messagebox.showinfo("success", f"Route added: {source} — {dest}")

def draw_graph(graph, mst_edges=None):
    pos = nx.spring_layout(graph)
    plt.figure(figsize=(9, 7))

    nx.draw_networkx_nodes(graph, pos, node_color='pink', node_size=600)
    nx.draw_networkx_labels(graph, pos)

    if mst_edges:
        nx.draw_networkx_edges(graph, pos, edgelist=mst_edges, edge_color='green', width=2)
        other_edges = [e for e in graph.edges if e not in mst_edges]
        nx.draw_networkx_edges(graph, pos, edgelist=other_edges, edge_color='lightblue')
    else:
        nx.draw_networkx_edges(graph, pos, edge_color='gray')

    edge_labels = {
        (u, v): f"{d['cost']}$/{d['time']}m/{d['current_capacity']}/{d['capacity']}"
        for u, v, d in graph.edges(data=True)
    }
    nx.draw_networkx_edge_labels(graph, pos, edge_labels=edge_labels, font_size=8)

    plt.title("University Network" if not mst_edges else "Minimum Spanning Tree")
    plt.axis('off')
    plt.tight_layout()
    plt.show()

def generate_mst():
    if not G.edges:
        messagebox.showerror("error", "no routes to generate MST.")
        return

    T = nx.minimum_spanning_tree(G, weight='cost')
    draw_graph(G, T.edges)

def draw_current_graph():
    if not G.nodes:
        messagebox.showerror("error", "universities empty")
        return
    draw_graph(G)

# Dijkstra-based route suggestion
def suggest_route(source, dest, criterion):
    if criterion not in ['cost', 'time']:
        raise ValueError("criterion must be 'cost' or 'time'")

    for u, v, data in G.edges(data=True):
        data['weight'] = data[criterion]

    try:
        path = nx.dijkstra_path(G, source, dest, weight='weight')
    except nx.NetworkXNoPath:
        return None

    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        if G[u][v]['current_capacity'] <= 0:
            return None
    return path

def process_reservation(student_name, source, dest, criterion):
    global reservation_counter

    path = suggest_route(source, dest, criterion)
    if path:
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            G[u][v]['current_capacity'] -= 1
        messagebox.showinfo("reservation", f"{student_name} booked: {' → '.join(path)}")
    else:
        priority = time.time()
        pending_reservations.put((priority, reservation_counter, (student_name, source, dest, criterion)))
        reservation_counter += 1
        messagebox.showinfo("Waiting List", f"No available route now. {student_name} added to queue.")

def process_pending_reservations():
    global pending_reservations
    temp_queue = PriorityQueue()

    while not pending_reservations.empty():
        item = pending_reservations.get()
        name, src, dst, crit = item[2]

        path = find_best_available_route(src, dst, crit)
        if path:
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                G[u][v]['current_capacity'] -= 1
            messagebox.showinfo("Reservation Cleared", f"{name} booked from queue: {' → '.join(path)}")
        else:
            temp_queue.put(item)

    pending_reservations = temp_queue




def travel_request():
    if len(G.nodes) < 2:
        messagebox.showerror("error", "At least two universities required.")
        return

    win = tk.Toplevel(root)
    win.title("Travel Request")

    tk.Label(win, text="Student Name:").grid(row=0, column=0)
    s_name = tk.Entry(win)
    s_name.grid(row=0, column=1)

    tk.Label(win, text="From:").grid(row=1, column=0)
    source_var = tk.StringVar(win)
    source_var.set(list(G.nodes)[0])
    tk.OptionMenu(win, source_var, *G.nodes).grid(row=1, column=1)

    tk.Label(win, text="To:").grid(row=2, column=0)
    dest_var = tk.StringVar(win)
    dest_var.set(list(G.nodes)[0])
    tk.OptionMenu(win, dest_var, *G.nodes).grid(row=2, column=1)

    tk.Label(win, text="Route Criterion:").grid(row=3, column=0)
    criterion_var = tk.StringVar(win)
    criterion_var.set("time")
    tk.OptionMenu(win, criterion_var, "time", "cost").grid(row=3, column=1)


    def confirm():
        name = s_name.get()
        src = source_var.get()
        dst = dest_var.get()
        crit = criterion_var.get()

        if not name or src == dst:
            messagebox.showerror("Error", "Invalid input.")
            return


        path = find_best_available_route(src, dst, crit)
        if path:
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                G[u][v]['current_capacity'] -= 1
            messagebox.showinfo("reservation Confirmed", f"{name} booked: {' → '.join(path)}")
        else:
            priority = time.time()
            global reservation_counter
            pending_reservations.put((priority, reservation_counter, (name, src, dst, crit)))
            reservation_counter += 1
            messagebox.showinfo("Waiting List", f"No available route. {name} added to queue.")
            draw_live_graph_heatmap()

        win.destroy()

    tk.Button(win, text="Confirm", command=confirm).grid(row=6, column=0, columnspan=2, pady=10)




def find_best_available_route(source, dest, criterion):
    if source not in G.nodes or dest not in G.nodes:
        return None

    temp_G = G.copy()

    weight_key = criterion

    try:
        path = nx.dijkstra_path(temp_G, source, dest, weight=weight_key)
    except nx.NetworkXNoPath:
        return None

    while True:
        path_valid = True
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            if G[u][v]['current_capacity'] <= 0:
                temp_G.remove_edge(u, v)
                path_valid = False
                break

        if path_valid:
            return path

        try:
            path = nx.dijkstra_path(temp_G, source, dest, weight=weight_key)
        except nx.NetworkXNoPath:
            return None

def view_reservations():
    if pending_reservations.empty():
        messagebox.showinfo("Reservations", "No pending reservations.")
        return

    win = tk.Toplevel(root)
    win.title("Pending Reservations")

    tk.Label(win, text="Name", width=15, borderwidth=1, relief="solid").grid(row=0, column=0)
    tk.Label(win, text="From", width=10, borderwidth=1, relief="solid").grid(row=0, column=1)
    tk.Label(win, text="To", width=10, borderwidth=1, relief="solid").grid(row=0, column=2)
    tk.Label(win, text="Criterion", width=12, borderwidth=1, relief="solid").grid(row=0, column=3)

    temp_list = list(pending_reservations.queue)
    temp_list.sort()

    for idx, item in enumerate(temp_list):
        priority, _, data = item
        name, src, dst, crit= data

        tk.Label(win, text=name, borderwidth=1, relief="solid").grid(row=idx + 1, column=0)
        tk.Label(win, text=src, borderwidth=1, relief="solid").grid(row=idx + 1, column=1)
        tk.Label(win, text=dst, borderwidth=1, relief="solid").grid(row=idx + 1, column=2)
        tk.Label(win, text=crit, borderwidth=1, relief="solid").grid(row=idx + 1, column=3)

def draw_live_graph_heatmap():
    pos = nx.spring_layout(G)
    plt.figure(figsize=(8, 6))

    # draw nodes
    nx.draw_networkx_nodes(G, pos, node_color='lightblue', node_size=500)

    # draw labels
    nx.draw_networkx_labels(G, pos)

    edge_colors = []
    for u, v, data in G.edges(data=True):
        used = data['capacity'] - data['current_capacity']
        capacity = data['capacity']
        usage_ratio = used / capacity if capacity > 0 else 0

        if usage_ratio == 0:
            edge_colors.append('green')
        elif usage_ratio < 0.5:
            edge_colors.append('yellow')
        elif usage_ratio < 1:
            edge_colors.append('orange')
        else:
            edge_colors.append('red')

    nx.draw_networkx_edges(G, pos, edge_color=edge_colors, width=2)

    edge_labels = {(u, v): f"{G[u][v]['current_capacity']}/{G[u][v]['capacity']}" for u, v in G.edges()}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=8)

    plt.title("Route Usage Heatmap")
    plt.axis('off')
    plt.tight_layout()
    plt.show()






## ui
root = tk.Tk()
root.title("University Network Manager")

button_frame = tk.Frame(root)
button_frame.pack(pady=20)

tk.Button(button_frame, text="Add University", width=25, height=2, command=add_university).grid(row=0, column=0, padx=5, pady=5)
tk.Button(button_frame, text="Add Route", width=25, height=2, command=add_route).grid(row=1, column=0, padx=5, pady=5)
tk.Button(button_frame, text="Generate MST & View", width=25, height=2, command=generate_mst).grid(row=2, column=0, padx=5, pady=5)
tk.Button(button_frame, text="View Current Graph", width=25, height=2, command=draw_current_graph).grid(row=3, column=0, padx=5, pady=5)
tk.Button(button_frame, text="Student Travel Request", width=25, height=2, command=travel_request).grid(row=4, column=0, padx=5, pady=5)
tk.Button(button_frame, text="Process Waiting Queue", width=25, height=2, command=process_pending_reservations).grid(row=5, column=0, padx=5, pady=5)
tk.Button(root, text="View Reservations", width=25, height=2,command=view_reservations).pack(pady=5)
tk.Button(button_frame, text="Exit", width=25, height=2, command=root.quit).grid(row=6, column=0, padx=5, pady=5)
tk.Button(root, text="View Route Heatmap", width=25, height=2, command=draw_live_graph_heatmap).pack(pady=5)



root.mainloop()

