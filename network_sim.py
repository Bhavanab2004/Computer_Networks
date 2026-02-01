import random
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import enum

# --- Configuration & Constants ---
SIM_SPEED = 1  # Multiplier for simulation steps per frame
LINK_CAPACITY = 20  # Packets per tick (router service rate)
BUFFER_SIZE = 50    # Router queue size
RTT_TICKS = 10      # Detection delay simulation

class PacketType(enum.Enum):
    DATA = 1
    ACK = 2

class Packet:
    def __init__(self, pid, sent_time, size=1):
        self.pid = pid
        self.sent_time = sent_time
        self.size = size

class Router:
    def __init__(self, buffer_size, processing_rate):
        self.queue = deque()
        self.buffer_size = buffer_size
        self.processing_rate = processing_rate # packets per tick
        self.dropped_count = 0

    def receive(self, packet):
        if len(self.queue) < self.buffer_size:
            self.queue.append(packet)
            return True # Queued
        else:
            self.dropped_count += 1
            return False # Dropped

    def tick(self):
        # Process packets
        processed = []
        for _ in range(int(self.processing_rate)):
            if self.queue:
                processed.append(self.queue.popleft())
        return processed

    def get_queue_size(self):
        return len(self.queue)

class Receiver:
    def __init__(self):
        self.received = []

    def receive(self, packet, current_time):
        self.received.append((packet.pid, current_time))
        # Provide ACK immediately for simplicity, sender handles RTT delay
        return Packet(packet.pid, current_time, size=0) # ACK packet

# --- Base Sender (Congestion Control) ---
class Sender:
    def __init__(self, name):
        self.name = name
        self.cwnd = 1.0
        self.ssthresh = 32.0
        self.packets_in_flight = 0
        self.next_pid = 0
        self.acked_packets = 0
        self.loss_detected = False
        self.state = "Slow Start"

    def get_window_size(self):
        return int(self.cwnd)

    def on_ack(self, ack_packet):
        # Base implementation: just track inflight
        self.packets_in_flight = max(0, self.packets_in_flight - 1)
        self.acked_packets += 1

    def on_loss(self):
        self.packets_in_flight = max(0, self.packets_in_flight - 1)
        self.loss_detected = True

    def update_strategy(self):
        # To be implemented by subclasses
        pass

# --- 1. Baseline Algorithm (No Congestion Avoidance) ---
class SenderBaseline(Sender):
    def update_strategy(self):
        # Naive: Just keep increasing until a cap, disregard loss mostly
        # We increase linearly always
        self.cwnd += 0.5 
        self.state = "Unchecked Growth"

    def on_loss(self):
        super().on_loss()
        # Baseline doesn't care about loss effectively (or minimal reaction)
        pass 

# --- 2. TCP Tahoe ---
class SenderTahoe(Sender):
    def on_ack(self, ack_packet):
        super().on_ack(ack_packet)
        if self.cwnd < self.ssthresh:
            self.cwnd += 1.0 # Slow Start (exponential)
            self.state = "Slow Start"
        else:
            self.cwnd += 1.0 / self.cwnd # Congestion Avoidance (linear)
            self.state = "Cong. Avoidance"

    def on_loss(self):
        super().on_loss()
        self.ssthresh = max(1, self.cwnd / 2.0)
        self.cwnd = 1.0
        self.state = "Fast Retransmit"

# --- 3. TCP Reno ---
class SenderReno(Sender):
    def on_ack(self, ack_packet):
        super().on_ack(ack_packet)
        if self.cwnd < self.ssthresh:
            self.cwnd += 1.0 # Slow Start
            self.state = "Slow Start"
        else:
            self.cwnd += 1.0 / self.cwnd # Congestion Avoidance
            self.state = "Cong. Avoidance"

    def on_loss(self):
        super().on_loss()
        self.ssthresh = max(1, self.cwnd / 2.0)
        self.cwnd = self.ssthresh # Fast Recovery (skip slow start)
        self.state = "Fast Recovery"

# --- 4. AIMD ---
class SenderAIMD(Sender):
    def on_ack(self, ack_packet):
        super().on_ack(ack_packet)
        # Additive Increase
        self.cwnd += 1.0 / self.cwnd
        self.state = "Additive Incr."

    def on_loss(self):
        super().on_loss()
        # Multiplicative Decrease
        self.cwnd = max(1.0, self.cwnd * 0.5)
        self.state = "Mult. Decrease"


# --- Simulation Core ---
class Simulation:
    def __init__(self, sender_type):
        self.router = Router(BUFFER_SIZE, LINK_CAPACITY)
        self.receiver = Receiver()
        self.time = 0
        self.sender_type = sender_type
        
        if sender_type == "Baseline":
            self.sender = SenderBaseline("Baseline")
        elif sender_type == "Tahoe":
            self.sender = SenderTahoe("Tahoe")
        elif sender_type == "Reno":
            self.sender = SenderReno("Reno")
        elif sender_type == "AIMD":
            self.sender = SenderAIMD("AIMD")
        else:
            self.sender = SenderBaseline("Default")

        # History for plotting
        self.times = []
        self.cwnd_history = []
        self.queue_history = []
        self.loss_events = [] # (time, val)

    def step(self):
        self.time += 1
        
        # 1. Sender sends packets based on Window
        # Simple logical model: if in_flight < cwnd, send
        # We assume RTT is tracked conceptually. 
        # For this sim, we just push to router.
        
        can_send = int(self.sender.cwnd) - self.sender.packets_in_flight
        # Limit burst for stability in discrete sim
        can_send = max(0, min(can_send, 10)) 
        
        for _ in range(int(can_send)):
            pkt = Packet(self.sender.next_pid, self.time)
            success = self.router.receive(pkt)
            if success:
                self.sender.packets_in_flight += 1
                self.sender.next_pid += 1
            else:
                # Immediate drop detection (simplified)
                # In real TCP, this is detected by timeout or dupacks
                self.sender.on_loss()
                self.loss_events.append((self.time, 1)) # Mark loss

        # 2. Router processes packets
        # In this simplified model, processed packets are "acked" after RTT/2
        processed = self.router.tick()
        
        # 3. Receiver & ACKs (Simplified: immediate ACK back to sender logic)
        for pkt in processed:
             # ACK reaches sender
             self.sender.on_ack(None)
             
        # Update strategy based on events
        self.sender.update_strategy()

        # Record data
        self.times.append(self.time)
        self.cwnd_history.append(self.sender.cwnd)
        self.queue_history.append(self.router.get_queue_size())


# --- Visualization ---

# Global reference to current sim
current_sim = None
def init_sim(mode):
    global current_sim
    current_sim = Simulation(mode)

init_sim("Baseline") # Start with Baseline

fig = plt.figure(figsize=(12, 8))
fig.suptitle("Network Congestion Control Simulation", fontsize=16)

ax1 = fig.add_subplot(3, 1, 1)
ax2 = fig.add_subplot(3, 1, 2)
ax3 = fig.add_subplot(3, 1, 3)

# Data containers for smooth plotting (keep last N points)
VISIBLE_WINDOW = 200

def update(frame):
    # Run simulation forward multiple steps per frame for speed
    for _ in range(SIM_SPEED):
        current_sim.step()

    # Get data slice
    times = current_sim.times[-VISIBLE_WINDOW:]
    cwnd = current_sim.cwnd_history[-VISIBLE_WINDOW:]
    queue = current_sim.queue_history[-VISIBLE_WINDOW:]
    
    # Clear axes
    ax1.clear()
    ax2.clear()
    ax3.clear()

    # --- Plot 1: Congestion Window ---
    ax1.plot(times, cwnd, color='blue', label='CWND')
    ax1.set_ylabel("Congestion Window")
    ax1.set_title(f"Algorithm: {current_sim.sender.name} | State: {current_sim.sender.state}")
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # --- Plot 2: Queue Size ---
    ax2.plot(times, queue, color='orange', label='Router Queue')
    ax2.axhline(y=BUFFER_SIZE, color='r', linestyle='--', label='Buffer Max')
    ax2.set_ylabel("Queue Size (Packets)")
    ax2.set_ylim(0, BUFFER_SIZE * 1.2)
    ax2.legend(loc='upper left')
    ax2.grid(True, alpha=0.3)

    # --- Plot 3: Packet Loss Events ---
    # Filter loss events in window
    if times:
        min_t = times[0]
        max_t = times[-1]
        losses = [t for t, _ in current_sim.loss_events if min_t <= t <= max_t]
        if losses:
            ax3.scatter(losses, [1]*len(losses), color='red', marker='x', s=50, label='Packet Loss')
    
    ax3.set_ylabel("loss Event")
    ax3.set_yticks([])
    ax3.set_xlabel("Simulation Time (Ticks)")
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)

# Interactive Buttons
from matplotlib.widgets import Button

# Button callback factory
def make_callback(mode):
    def callback(event):
        init_sim(mode)
    return callback

# Adjust layout for buttons
plt.subplots_adjust(bottom=0.2)
# Button positions
btn_ax1 = plt.axes([0.1, 0.05, 0.15, 0.075])
btn_ax2 = plt.axes([0.3, 0.05, 0.15, 0.075])
btn_ax3 = plt.axes([0.5, 0.05, 0.15, 0.075])
btn_ax4 = plt.axes([0.7, 0.05, 0.15, 0.075])

b1 = Button(btn_ax1, 'Baseline')
b1.on_clicked(make_callback("Baseline"))

b2 = Button(btn_ax2, 'AIMD')
b2.on_clicked(make_callback("AIMD"))

b3 = Button(btn_ax3, 'TCP Tahoe')
b3.on_clicked(make_callback("Tahoe"))

b4 = Button(btn_ax4, 'TCP Reno')
b4.on_clicked(make_callback("Reno"))

ani = animation.FuncAnimation(fig, update, interval=50)
plt.show()
