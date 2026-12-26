#include <cstddef>
#include <cstdlib>
#include <cstring>

// Deliberate Layer 1/3 fixture: integer overflow before allocation + missing bounds check.
char* copy_packet(const char* src, size_t count, size_t elem_size) {
    char* buf = static_cast<char*>(std::malloc(count * elem_size));
    if (!buf) return nullptr;
    std::memcpy(buf, src, count * elem_size);
    return buf;
}
