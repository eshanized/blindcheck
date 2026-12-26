# Architecture Adapter: Embedded Software

- **Support status:** `partially_supported` *(detailed verification and QEMU/KVM isolation checklists provided; hardware-in-the-loop cannot be simulated solely by static inspection)*
- **Signals:** `no_std`, FreeRTOS/Zephyr, ARM/RISC-V linker scripts (`*.ld`), HAL/CMSIS headers, firmware/bootloader code, C/C++/Rust bare-metal.
- **Primary risk focus:**
  - **Reliability & Safety:** stack overflow (recursion, VLAs, large locals), heap fragmentation/unbounded allocation, ISR (interrupt service routine) safety (no blocking, malloc, or non-reentrant calls), `volatile` / DMA cache coherency / memory barriers, watchdog servicing, brownout/power-loss flash atomicity (A/B slots, CRC/journal).
  - **Mathematical:** fixed-point scaling & saturation, ADC/sensor integer overflow, timer rollover (`(uint32_t)(now - start) >= timeout`), unit conversions (mV vs. V, us vs. ms), CRC endianness.
  - **Security:** secure boot signature verification (constant-time, vetted crypto — Ed25519/ECDSA/RSA-PSS), anti-rollback monotonic version counters, debug/JTAG/SWD production lockouts, hardcoded keys in flash/ROM, strict bounds checks on BLE/UART/SPI/I2C/CAN/USB/radio packet parsers.
  - **Architectural:** linker memory map overlaps (stack/heap/DMA regions), bootloader↔app handoff ABI, privilege separation (MPU/TrustZone), vendor SDK update pinning.

## Isolated Emulation Checklist (QEMU / Renode)

When target hardware is unavailable, run firmware/unit tests inside an isolated emulator or host test harness:

1. Never execute untrusted flashing scripts or access host USB/serial/JTAG devices without explicit authorization.
2. Run host-compiled unit tests (Unity/CppUTest/KUnit/`cargo test`) with `-fsanitize=address,undefined` in a temp directory (`mktemp -d`).
3. For QEMU smoke runs, use explicit timeouts (`timeout 60 qemu-system-arm ... -nographic -no-reboot`), no host network bridge (`-nic none`), and read-only firmware images (`-drive ...,readonly=on`).
4. Verify linker map (`-Wl,-Map=...`) symbol placement, stack-usage reports (`-fstack-usage`), and ELF section hardening flags (`checksec`/`readelf -l -S`).
5. **Known limitations:** Real-time interrupt latency, silicon errata, analog/RF behavior, DMA bus contention, and physical fault injection (glitching/power loss) cannot be proven in emulation alone and must be recorded as hardware verification gaps.
