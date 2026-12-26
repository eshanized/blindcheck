# Language Adapter: C++

- **Support status:** `explicitly_supported`
- **Identification:** `*.cpp`, `*.cc`, `*.cxx`, `*.hpp`, `*.hh`, `*.hxx`, `CMakeLists.txt`, `meson.build`
- **Common failure modes:**
  - Dangling references/iterators/`std::string_view`/`std::span` lifetime bugs.
  - Container invalidation during mutation/iteration, unchecked `operator[]` vs. `.at()`.
  - Exception safety gaps (throwing in destructors, partial state mutation, resource leaks without RAII).
  - Object slicing, missing virtual destructors, rule of 3/5/0 violations, `shared_ptr` reference cycles.
  - Signed overflow, implicit narrowing conversions, iterator end dereference, UB in uninitialized members.
  - Data races, lock-order inversions, `std::atomic` weak memory ordering bugs, condition-variable spurious wakeups without predicate loop.
- **Static & dynamic tools:** `g++`/`clang++` (`-Wall -Wextra -Wconversion -Wshadow`), `clang-tidy`, `cppcheck`, `valgrind`, ASan/UBSan/TSan/MSan, `libFuzzer`, `AFL++`, GoogleTest/Catch2.
- **Recommended commands (temp build dir):**
  - `clang++ -fsyntax-only -std=c++20 -Wall -Wextra -Wconversion <file.cpp>`
  - Run tests compiled with `-fsanitize=address,undefined` and separately `-fsanitize=thread`
- **Layer focus:** All C adapter concerns plus RAII ownership, move semantics (use-after-move), exception safety guarantees (basic/strong/nothrow), template constraint errors, and ABI compatibility.
- **Known limitations:** Heavy template instantiation and build-system macros (`CMake`, Bazel) can obscure exact compilation flags without building.
