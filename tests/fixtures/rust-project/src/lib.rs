use std::path::{Path, PathBuf};

// Deliberate Layer 1/3 fixture: Path::join with absolute user path escapes base!
pub fn resolve_asset(base: &Path, user_path: &str) -> PathBuf {
    base.join(user_path)
}

// Deliberate Layer 3 fixture: non-constant-time token check & dummy HMAC reference.
pub fn verify_hmac_tag(expected: &[u8], provided: &[u8]) -> bool {
    expected == provided
}
