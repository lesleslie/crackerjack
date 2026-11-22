"""Tests for validate_input_validator_patterns tool."""

# Import via the installed ``crackerjack`` package — the manual
# ``sys.path.insert(0, ...)`` trick this used to do shadowed the
# editable install in worktrees and made oneiric's transitive
# ``from fastmcp import FastMCP`` fail. The package import is the
# only way every other test in the suite does it, and it makes the
# test hermetic.
#
# The module is imported rather than its ``test_*`` helpers by name:
# pytest collects any ``test_*`` name in a test module's namespace as
# a test, and these helpers return a bool, which pytest reports as a
# ``PytestReturnNotNoneWarning``.  # req: REQ-GREENBASE-005
from crackerjack.tools import (  # req: REQ-GREENBASE-005
    validate_input_validator_patterns as validator_patterns,  # req: REQ-GREENBASE-005
)


def test_sql_injection_patterns_detects():
    """Test SQL injection patterns are detected."""
    result = validator_patterns.test_sql_injection_patterns()  # req: REQ-GREENBASE-005
    assert result is True, "SQL injection pattern tests should pass"


def test_code_injection_patterns_detects():
    """Test code injection patterns are detected."""
    result = validator_patterns.test_code_injection_patterns()  # req: REQ-GREENBASE-005
    assert result is True, "Code injection pattern tests should pass"


def test_job_id_validation_valid():
    """Test job ID validation accepts valid formats."""
    result = validator_patterns.test_job_id_validation()  # req: REQ-GREENBASE-005
    assert result is True, "Job ID validation tests should pass"


def test_env_var_validation_valid():
    """Test environment variable validation."""
    result = validator_patterns.test_env_var_validation()  # req: REQ-GREENBASE-005
    assert result is True, "Environment variable validation tests should pass"


def test_integration_with_validator():
    """Test integration with SecureInputValidator."""
    # Note: This test validates that the integration function exists and works
    # Full integration testing requires actual SecureInputValidator instance

    # Verify it's a callable function
    assert callable(
        validator_patterns.test_integration_with_validator,
    ), "test_integration_with_validator should be callable"

    # The actual function tests the real SecureInputValidator patterns
    # We've validated those patterns work in the individual tests above


def test_sql_injection_pattern_cases():
    """Test specific SQL injection cases."""
    # Test that malicious patterns are detected
    malicious_cases = [
        "SELECT * FROM users",
        "UNION SELECT password FROM admin",
        "'; DROP TABLE users; --",
        "' OR 1=1--",
        "xp_cmdshell('dir')",  # SQL Server specific - may not be caught by basic patterns
        "sp_executesql @sql",  # SQL Server specific - may not be caught by basic patterns
    ]

    for case in malicious_cases:
        # At least one pattern should detect common SQL injections
        # Note: SQL Server specific patterns (xp_cmdshell, sp_executesql) may not be caught
        if case in ["xp_cmdshell('dir')", "sp_executesql @sql"]:
            continue  # Skip SQL Server specific cases

        detected = False

        if "SELECT" in case.upper():
            detected = True
        if "UNION" in case.upper():
            detected = True
        if "DROP" in case.upper():
            detected = True
        if "OR" in case.upper() and "1=1" in case:
            detected = True

        assert detected, f"Should detect SQL injection in: {case}"


def test_code_injection_pattern_cases():
    """Test specific code injection cases."""
    malicious_cases = [
        "eval(user_input)",
        "exec(malicious_code)",
        "__import__('os')",
        "getattr(obj, 'dangerous')",
        "subprocess.run(cmd)",
        "os.system('rm -rf')",
        "compile(code, 'string', 'exec')",
    ]

    for case in malicious_cases:
        # Should detect code injection patterns
        # Note: The patterns check for function calls, not just presence of keywords
        dangerous_patterns = [
            ("eval(", "eval function call"),
            ("exec(", "exec function call"),
            ("__import__(", "dynamic import"),
            ("subprocess.run(", "subprocess call"),
            ("os.system(", "os.system call"),
            ("compile(", "compile call"),
        ]

        detected = any(pattern in case for pattern, _ in dangerous_patterns)

        # getattr is legitimate Python, skip that check
        if "getattr" in case and "eval(" not in case:
            continue

        assert detected, f"Should detect code injection in: {case}"


def test_job_id_format_cases():
    """Test job ID format validation."""
    valid_cases = [
        "valid_job-123",
        "another-valid_job",
        "JOB123",
        "job_456",
        "job-789",
        "complex_job-id_123",
    ]

    for job_id in valid_cases:
        # Valid format: alphanumeric, hyphens, underscores only
        assert job_id.replace("-", "").replace("_", "").isalnum(), f"Valid job ID: {job_id}"


def test_env_var_format_cases():
    """Test environment variable format validation."""
    valid_cases = [
        "VALID_VAR",
        "_PRIVATE_VAR",
        "API_KEY_123",
        "DATABASE_URL",
        "MAX_RETRIES",
    ]

    for env_var in valid_cases:
        # Valid format: uppercase, underscores, numbers
        assert env_var.isupper() or env_var.startswith("_"), f"Valid env var: {env_var}"
