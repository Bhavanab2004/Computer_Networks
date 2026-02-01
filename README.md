# Network Congestion Control Simulation

A real-time Python simulation demonstrating **Network Congestion**, **Congestion Collapse**, and **Congestion Avoidance Algorithms**. This project visualizes how different TCP congestion control strategies behave under a bottleneck constraint.

## Project Objective
To compare the behavior of a network without flow control versus one with standard congestion avoidance algorithms.

## Algorithms Implemented
1.  **Baseline (No Control)**:
    - Sender increases rate continuously.
    - Ignores packet loss.
    - **Result**: Congestion collapse, queue overflows, high packet loss.
2.  **AIMD (Additive Increase Multiplicative Decrease)**:
    - Increases Window linearly (+1/RTT).
    - Decreases Window multiplicatively (x0.5) on loss.
    - **Result**: Stable "Sawtooth" pattern.
3.  **TCP Tahoe**:
    - Uses **Slow Start** (exponential growth) initially.
    - On packet loss, resets Congestion Window (cwnd) to **1**.
    - Re-enters Slow Start.
4.  **TCP Reno**:
    - Uses **Slow Start** initially.
    - Uses **Fast Recovery** on packet loss: cuts cwnd to **half** (instead of 1).
    - Skips Slow Start after loss recovery.

## Requirements
*   Python 3.x
*   Matplotlib (`pip install matplotlib`)

## How to Run
1.  Open a terminal in this directory.
2.  Run the simulation:
    ```bash
    python network_sim.py
    ```
3.  A window will appear with real-time graphs.
4.  Use the buttons at the bottom to switch between algorithms dynamically.

## Visualization Guide
*   **Top Graph (CWND)**: Shows the Congestion Window size over time. Look for the "sawtooth" pattern in AIMD/Reno/Tahoe vs. unchecked growth in Baseline.
*   **Middle Graph (Queue Size)**: Shows the number of packets in the router's buffer. Red line indicates max buffer size.
*   **Bottom Graph (Packet Loss)**: Red 'X' markers indicate dropped packets due to buffer overflow or congestion control drops.

## Key Observations
*   **Congestion Collapse**: Observe the Baseline algorithm filling the queue and causing constant packet loss.
*   **Stability**: Observe how AIMD, Tahoe, and Reno keep the queue from staying full 100% of the time.
*   **Efficiency**: Compare Tahoe vs. Reno. Reno should generally maintain a higher average window size because it doesn't drop to 0 on every loss.
