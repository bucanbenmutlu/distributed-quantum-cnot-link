#!/usr/bin/env python3
"""
Qiskit simülasyonu — Dağıtık işlemciler arası dolanıklık kapısı (CNOT_link)
(1. sürüm - FIX: save_density_matrix eklendi)
"""

from __future__ import annotations

import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qiskit import QuantumCircuit, QuantumRegister
from qiskit.quantum_info import Statevector, DensityMatrix, state_fidelity
from qiskit_aer import AerSimulator
from qiskit_aer.noise import (
    NoiseModel, depolarizing_error, amplitude_damping_error, phase_damping_error
)

np.random.seed(42)


def bell_phi_plus_dm() -> DensityMatrix:
    sv = Statevector.from_label('00')
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    sv = sv.evolve(qc)
    return DensityMatrix(sv)


BELL_DM = bell_phi_plus_dm()


def build_monolithic_bell_circuit() -> QuantumCircuit:
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    return qc


def build_distributed_bell_circuit() -> QuantumCircuit:
    q = QuantumRegister(2, 'q')  # q[0] = A, q[1] = B
    qc = QuantumCircuit(q)
    qc.h(q[0])
    qc.cx(q[0], q[1])
    return qc


def make_monolithic_noise_model(p1=0.001, p2=0.01) -> NoiseModel:
    nm = NoiseModel()
    oneq = depolarizing_error(p1, 1)
    twoq = depolarizing_error(p2, 2)
    for g in ['id', 'x', 'y', 'z', 'h', 's', 'sdg', 'rx', 'ry', 'rz']:
        nm.add_all_qubit_quantum_error(oneq, g)
    nm.add_all_qubit_quantum_error(twoq, 'cx')
    return nm


def make_distributed_noise_model(
    p1=0.001,
    p2_local=0.01,
    p2_link=0.03,
    T1_link=None,
    Tphi_link=None,
    link_duration=300e-9,
) -> NoiseModel:
    nm = NoiseModel()
    oneq_local = depolarizing_error(p1, 1)
    twoq_local = depolarizing_error(p2_local, 2)
    for g in ['id', 'x', 'y', 'z', 'h', 's', 'sdg', 'rx', 'ry', 'rz']:
        nm.add_all_qubit_quantum_error(oneq_local, g)
    nm.add_all_qubit_quantum_error(twoq_local, 'cx')
    link_error = depolarizing_error(p2_link, 2)
    if T1_link is not None and T1_link != 0:
        p_amp = 1.0 - np.exp(-link_duration / T1_link)
        amp = amplitude_damping_error(p_amp)
        link_error = link_error.compose(amp.tensor(amp))
    if Tphi_link is not None and Tphi_link != 0:
        p_phase = 1.0 - np.exp(-link_duration / Tphi_link)
        ph = phase_damping_error(p_phase)
        link_error = link_error.compose(ph.tensor(ph))
    nm.add_quantum_error(link_error, 'cx', [0, 1])
    return nm


def circuit_state_fidelity(qc: QuantumCircuit, noise_model: NoiseModel | None = None) -> float:
    sim = AerSimulator(method='density_matrix', noise_model=noise_model)
    qc_dm = qc.copy()
    # Kritik: Yoğunluk matrisini kaydet
    try:
        qc_dm.save_density_matrix()
    except Exception:
        try:
            qc_dm.save_state()
        except Exception:
            pass

    result = sim.run(qc_dm).result()
    data = result.data(0)

    if 'density_matrix' in data:
        rho = DensityMatrix(data['density_matrix'])
    elif 'state' in data:
        rho = DensityMatrix(data['state'])
    else:
        raise RuntimeError(f"Simulator çıktısında 'density_matrix' veya 'state' yok. Mevcut anahtarlar: {list(data.keys())}")
    return state_fidelity(rho, BELL_DM)


def find_equality_index(values: np.ndarray, target: float) -> int:
    return int(np.argmin(np.abs(values - target)))


def main():
    parser = argparse.ArgumentParser(description="Dağıtık CNOT link fidelite süpürme simülasyonu (FIX)")
    parser.add_argument("--p1", type=float, default=0.001)
    parser.add_argument("--p2-local", type=float, default=0.01)
    parser.add_argument("--p2-link-min", type=float, default=0.0)
    parser.add_argument("--p2-link-max", type=float, default=0.05)
    parser.add_argument("--p2-link-steps", type=int, default=21)
    parser.add_argument("--T1-link", type=float, default=50e-6)
    parser.add_argument("--Tphi-link", type=float, default=30e-6)
    parser.add_argument("--link-duration", type=float, default=300e-9)
    parser.add_argument("--plot-file", type=str, default="link_sweep.png")
    args = parser.parse_args()

    T1_link = None if args.T1_link == 0 else args.T1_link
    Tphi_link = None if args.Tphi_link == 0 else args.Tphi_link

    monolithic_qc = build_monolithic_bell_circuit()
    distributed_qc = build_distributed_bell_circuit()

    monolithic_nm = make_monolithic_noise_model(p1=args.p1, p2=args.p2_local)

    F_mono = circuit_state_fidelity(monolithic_qc, noise_model=monolithic_nm)

    p_link_vals = np.linspace(args.p2_link_min, args.p2_link_max, args.p2_link_steps)
    fids = []
    for p_link in p_link_vals:
        nm = make_distributed_noise_model(
            p1=args.p1,
            p2_local=args.p2_local,
            p2_link=p_link,
            T1_link=T1_link,
            Tphi_link=Tphi_link,
            link_duration=args.link_duration,
        )
        fids.append(circuit_state_fidelity(distributed_qc, noise_model=nm))

    fids = np.array(fids)
    idx = find_equality_index(fids, F_mono)

    print(f"Monolitik (tek yonga) fidelite:   {F_mono:.6f}")
    print(f"Dağıtık (link CNOT) fidelite @ p2_link={p_link_vals[idx]:.6f}: {fids[idx]:.6f}")
    print(f"≈ Eşitlik noktası p2_link ≈ {100.0 * p_link_vals[idx]:.3f}%  (adım={idx+1}/{len(p_link_vals)})")

    plt.figure()
    plt.plot(100 * p_link_vals, fids, marker='o', label='Dağıtık: fidelite vs link hatası')
    plt.axhline(F_mono, linestyle='--', label=f'Monolitik referans (F={F_mono:.4f})')
    plt.xlabel('Link iki-kapı depolarizasyon hatası (%)')
    plt.ylabel('Bell fidelitesi')
    plt.title('Uzak CNOT linki gürültüsünün etkisi (FIX)')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(args.plot_file, dpi=150)
    print(f"Grafik kaydedildi: {args.plot_file}")


if __name__ == "__main__":
    main()
