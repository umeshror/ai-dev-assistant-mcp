import pytest
from app.tools import analyze_code, scan_vulnerabilities, get_policies

@pytest.mark.asyncio
async def test_analyze_code_with_secrets():
    code = "api_key = 'sk-1234567890abcdef12345678'"
    findings = await analyze_code(code)
    assert any("secret" in f.lower() for f in findings)

@pytest.mark.asyncio
async def test_analyze_code_public_access():
    code = "host = '0.0.0.0'"
    findings = await analyze_code(code)
    assert any("public host" in f.lower() for f in findings)

@pytest.mark.asyncio
async def test_scan_vulnerabilities_sqli():
    code = "query = f'SELECT * FROM users WHERE id = {id}'"
    vulnerabilities = await scan_vulnerabilities(code)
    assert any("sql injection" in v.lower() for v in vulnerabilities)

@pytest.mark.asyncio
async def test_get_policies_fallback():
    # Pass None as rag_engine to trigger fallback
    policies = await get_policies("auth", rag_engine=None)
    assert len(policies) > 0
    assert any("Authentication" in p for p in policies)
