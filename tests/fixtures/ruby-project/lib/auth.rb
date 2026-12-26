# Deliberate Layer 3 fixture: multiline regex anchors ^/$ bypass validation in Ruby.
def valid_username?(name)
  !!(name =~ /^[a-z0-9_]+$/)
end
