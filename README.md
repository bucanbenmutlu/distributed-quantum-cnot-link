# Qiskit — Distributed Processors Entangling Gate (Remote CNOT Link)

This project simulates a *monolithic (single-chip)* quantum processor versus a *distributed* setup where two qubits live on different processors and interact through a *remote CNOT (CX) link*.

---

## 🎯 Goal
•⁠  ⁠Create a *Bell state (|Φ⁺⟩)* in both setups and measure *fidelity*.
•⁠  ⁠Quantify how the *remote link error rate* degrades performance in the distributed case.

---

## 🔧 Circuits
•⁠  ⁠*Monolithic:* ⁠ H(0) → CX(0→1) ⁠ on the same chip  
•⁠  ⁠*Distributed:* Same logical circuit, but ⁠ q0 ⁠ and ⁠ q1 ⁠ are treated as if they are on *different processors, and ⁠ CX ⁠ represents a **remote link* between chips.

---

## ⚡ Noise Model
•⁠  ⁠*Monolithic:* small *1-qubit* and *2-qubit* depolarizing errors.  
•⁠  ⁠*Distributed:* same local errors *+ link depolarization* ⁠ p_link ⁠ (extra noise only on the remote CX).  
  (Optional extensions like T₁/Tφ are in Step-2 repo.)

---

## 🧪 Simulation
•⁠  ⁠Backend: *Qiskit AerSimulator* in *density-matrix* mode.  
•⁠  ⁠Metric: *Fidelity* with target Bell state |Φ⁺⟩.  
•⁠  ⁠Sweep: ⁠ p_link ⁠ from *0% to 5%*.

---

## 📊 Results
•⁠  ⁠*Monolithic fidelity* stays high and nearly constant (≈ *0.992* in our run).  
•⁠  ⁠*Distributed fidelity* decreases *steadily* as ⁠ p_link ⁠ increases (0–5%).  
  This directly visualizes the cost of noisy inter-chip links.

<p align="center">
  <img src="figures/link_sweep.png" width="520"><br>
  <em>Bell fidelity vs. remote link depolarizing error (distributed vs monolithic reference)</em>
</p>

---

## ▶️ How to Run
```bash
pip install qiskit qiskit-aer matplotlib numpy
python simulation_v1_cnot_link.py


The script saves plots into figures/:
	•	figures/link_sweep.png


Repo Structure

/distributed-quantum-cnot-link
├── simulation_v1_cnot_link.py
├── README.md
└── figures/
    └── link_sweep.png

Why it matters

Remote entangling gates are essential for distributed quantum computing.
This simulation shows how link quality (error rate) impacts Bell-state generation, a building block for scaling beyond a single chip.
