<?php
// Deliberate Layer 3 fixture: loose comparison and unparameterized SQL query.
function find_user(PDO $pdo, string $id) {
    return $pdo->query("SELECT * FROM users WHERE id = '$id'")->fetch();
}
