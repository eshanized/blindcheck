# Architecture Adapter: Operating Systems & System Software

- **Support status:** `partially_supported` *(detailed kernel/userspace verification and QEMU/KVM isolation checklists provided; kernel runtime execution must occur in isolated VMs)*
- **Signals:** Kernel modules (`Kbuild`/`Kconfig`), eBPF programs, systemd units, privileged daemons, POSIX IPC, namespaces/seccomp/capabilities, allocators, filesystems, bootloaders.
- **Primary risk focus:**
  - **Security:** privilege boundaries (user↔kernel, root↔unprivileged), TOCTOU syscalls (use `openat2`/`O_NOFOLLOW`/FD-relative calls), symlink/hardlink races in `/tmp` or shared dirs, capability drop ordering (`setgroups` → `setgid` → `setuid`), seccomp/Landlock/namespace escapes, `copy_from_user`/`copy_to_user` bounds & double-fetch bugs, Spectre/speculative-bounds helpers where relevant.
  - **Reliability & Concurrency:** lock hierarchy & IRQ/softirq deadlock (`spin_lock_irqsave` vs. sleeping locks), RCU read-side rules, memory-ordering barriers, async-signal-safe handlers (POSIX allowlist only), FD/PID/zombie leaks, crash recovery & atomic rename+fsync, OOM handling.
  - **Mathematical:** page alignment (`PAGE_SIZE`), size/offset overflow, refcount wraparound/use-after-free, jiffies/timer wrap.
  - **Architectural:** kernel/userspace ABI stability, systemd hardening (`DynamicUser=yes`, `ProtectSystem=strict`, `PrivateTmp=yes`, `NoNewPrivileges=yes`, `CapabilityBoundingSet=`, `SystemCallFilter=`), privilege separation.

## Isolated Verification Checklist (KUnit / QEMU / KVM)

1. **Never load untrusted kernel modules or run experimental eBPF/sysctl/mount commands on the host OS.**
2. Validate systemd units non-destructively: `systemd-analyze verify <unit>` and `systemd-analyze security <unit>` (read-only).
3. Run kernel unit logic with KUnit (`tools/testing/kunit/kunit.py run`) or userspace harnesses with ASan/UBSan/TSan inside a temp directory.
4. For runtime kernel tests, use an isolated QEMU/KVM guest with `-snapshot` (read-only rootfs), `-nic none` (unless explicitly approved), strict timeout, and serial console capture (`-nographic`). Enable `KASAN`, `UBSAN`, `KCSAN`, and `LOCKDEP` inside the test kernel where available.
5. Inspect eBPF programs with verifier-safe bounds checks and confirm no unbounded loops or unchecked map lookups.
6. **Known limitations:** Live hardware drivers, DMA/IOMMU behavior, vendor firmware interactions, and NUMA/SMP contention require dedicated isolated hardware/VM testbeds.
