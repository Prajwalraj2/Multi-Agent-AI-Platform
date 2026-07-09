"""
Code Tools - Tools for code analysis, generation, and review.

WHAT:
    Tools that help agents work with code:
    - Analyze code structure and quality
    - Generate new code from specifications
    - Review code for issues
    - Suggest tests

WHY:
    - Automation: Automate repetitive coding tasks
    - Quality: Consistent code review standards
    - Speed: Fast code generation and analysis

WHAT IT DOES:
    - analyze_code: Understand code structure
    - generate_code: Create new code
    - review_code: Find issues and improvements
    - suggest_tests: Recommend test cases
    - explain_code: Explain what code does
"""

from typing import Optional
import structlog
from langchain_core.tools import tool

from src.agents.tools.registry import register_tool, ToolCategory

logger = structlog.get_logger()


@tool
@register_tool(category=ToolCategory.CODE)
def analyze_code(
    code: str,
    language: str = "python",
    focus: str = "general",
) -> str:
    """
    Analyze code structure, complexity, and patterns.
    
    Use this tool to understand existing code before making changes
    or to assess code quality.
    
    Args:
        code: The code to analyze
        language: Programming language (python, javascript, etc.)
        focus: Analysis focus - "general", "security", "performance", "style"
        
    Returns:
        Analysis report with findings
    """
    logger.debug("Analyzing code", language=language, focus=focus)
    
    # Count basic metrics
    lines = code.strip().split('\n')
    total_lines = len(lines)
    code_lines = len([l for l in lines if l.strip() and not l.strip().startswith('#')])
    comment_lines = len([l for l in lines if l.strip().startswith('#')])
    
    # Detect patterns based on language
    patterns_found = []
    issues = []
    
    if language.lower() in ['python', 'py']:
        # Python-specific analysis
        if 'import *' in code:
            issues.append("Wildcard imports detected - consider explicit imports")
        if 'except:' in code and 'except Exception' not in code:
            issues.append("Bare except clause - consider catching specific exceptions")
        if 'print(' in code:
            patterns_found.append("Debug print statements present")
        if 'async def' in code:
            patterns_found.append("Async functions detected")
        if 'class ' in code:
            patterns_found.append("Class definitions found")
        if '@' in code:
            patterns_found.append("Decorators used")
            
    elif language.lower() in ['javascript', 'js', 'typescript', 'ts']:
        # JavaScript/TypeScript analysis
        if 'var ' in code:
            issues.append("'var' used - consider 'let' or 'const'")
        if '==' in code and '===' not in code:
            issues.append("Loose equality (==) used - consider strict equality (===)")
        if 'console.log' in code:
            patterns_found.append("Console logs present")
        if 'async ' in code:
            patterns_found.append("Async functions detected")
    
    # Security focus
    if focus == "security":
        security_issues = []
        if 'eval(' in code:
            security_issues.append("CRITICAL: eval() usage detected - potential code injection")
        if 'exec(' in code:
            security_issues.append("CRITICAL: exec() usage detected - potential code injection")
        if 'password' in code.lower() and '=' in code:
            security_issues.append("WARNING: Possible hardcoded password")
        if 'secret' in code.lower() or 'api_key' in code.lower():
            security_issues.append("WARNING: Possible hardcoded secrets")
        if security_issues:
            issues.extend(security_issues)
    
    # Build report
    report = f"""CODE ANALYSIS REPORT
====================
Language: {language}
Focus: {focus}

METRICS:
- Total lines: {total_lines}
- Code lines: {code_lines}
- Comment lines: {comment_lines}
- Comment ratio: {(comment_lines/total_lines*100):.1f}%

PATTERNS DETECTED:
{chr(10).join(f'- {p}' for p in patterns_found) if patterns_found else '- No notable patterns'}

ISSUES FOUND:
{chr(10).join(f'- {i}' for i in issues) if issues else '- No issues detected'}

RECOMMENDATIONS:
- {'Add more comments for better documentation' if comment_lines/total_lines < 0.1 else 'Good comment coverage'}
- Consider adding type hints for better maintainability
- Ensure proper error handling is in place
"""
    
    return report


@tool
@register_tool(category=ToolCategory.CODE)
def generate_code(
    description: str,
    language: str = "python",
    style: str = "clean",
    include_tests: bool = False,
) -> str:
    """
    Generate code based on a description.
    
    Use this tool to create new code from specifications.
    The generated code follows best practices for the language.
    
    Args:
        description: What the code should do (be specific)
        language: Target programming language
        style: Code style - "clean", "verbose", "minimal"
        include_tests: Whether to include test cases
        
    Returns:
        Generated code with explanation
    """
    logger.debug("Generating code", language=language, style=style)
    
    # This is a placeholder - in production, this would use the LLM
    # The agent will use its reasoning to generate actual code
    
    prompt_template = f"""
GENERATE CODE REQUEST
=====================
Description: {description}
Language: {language}
Style: {style}
Include Tests: {include_tests}

Please generate the code following these guidelines:
1. Follow {language} best practices
2. Include docstrings/comments
3. Handle edge cases
4. Use meaningful variable names
{'5. Include unit tests' if include_tests else ''}

Note: This tool prepares the request. The actual code generation 
happens through the agent's reasoning process.
"""
    
    return prompt_template


@tool
@register_tool(category=ToolCategory.CODE)
def review_code(
    code: str,
    language: str = "python",
    review_type: str = "comprehensive",
    context: Optional[str] = None,
) -> str:
    """
    Review code for issues, improvements, and best practices.
    
    Use this tool to perform code review on submitted code.
    Identifies bugs, security issues, and suggests improvements.
    
    Args:
        code: The code to review
        language: Programming language
        review_type: Type of review - "comprehensive", "quick", "security"
        context: Additional context about the code's purpose
        
    Returns:
        Detailed code review with findings and suggestions
    """
    logger.debug("Reviewing code", language=language, review_type=review_type)
    
    findings = {
        "critical": [],
        "warnings": [],
        "suggestions": [],
        "positives": [],
    }
    
    lines = code.strip().split('\n')
    
    # Basic checks for all languages
    for i, line in enumerate(lines, 1):
        # Long lines
        if len(line) > 100:
            findings["warnings"].append(f"Line {i}: Line too long ({len(line)} chars)")
        
        # Trailing whitespace
        if line != line.rstrip():
            findings["suggestions"].append(f"Line {i}: Trailing whitespace")
        
        # TODO/FIXME comments
        if 'TODO' in line or 'FIXME' in line:
            findings["warnings"].append(f"Line {i}: Contains TODO/FIXME")
    
    # Python-specific checks
    if language.lower() in ['python', 'py']:
        if 'import *' in code:
            findings["warnings"].append("Wildcard imports reduce code clarity")
        if 'except:' in code:
            findings["critical"].append("Bare except clause catches all exceptions including KeyboardInterrupt")
        if 'global ' in code:
            findings["warnings"].append("Global variables can make code harder to test")
        if 'def ' in code:
            findings["positives"].append("Functions are properly defined")
        if '"""' in code or "'''" in code:
            findings["positives"].append("Docstrings are present")
    
    # Security checks
    if review_type in ["comprehensive", "security"]:
        if 'eval(' in code or 'exec(' in code:
            findings["critical"].append("SECURITY: Dynamic code execution detected")
        if 'shell=True' in code:
            findings["critical"].append("SECURITY: Shell injection risk with shell=True")
        if 'pickle' in code:
            findings["warnings"].append("SECURITY: Pickle can execute arbitrary code")
    
    # Build review report
    report = f"""CODE REVIEW REPORT
==================
Language: {language}
Review Type: {review_type}
{'Context: ' + context if context else ''}

"""
    
    if findings["critical"]:
        report += "🔴 CRITICAL ISSUES:\n"
        report += '\n'.join(f"  - {f}" for f in findings["critical"]) + "\n\n"
    
    if findings["warnings"]:
        report += "🟡 WARNINGS:\n"
        report += '\n'.join(f"  - {f}" for f in findings["warnings"]) + "\n\n"
    
    if findings["suggestions"]:
        report += "💡 SUGGESTIONS:\n"
        report += '\n'.join(f"  - {f}" for f in findings["suggestions"]) + "\n\n"
    
    if findings["positives"]:
        report += "✅ POSITIVES:\n"
        report += '\n'.join(f"  - {f}" for f in findings["positives"]) + "\n\n"
    
    if not any(findings.values()):
        report += "No significant issues found. Code looks good!\n"
    
    report += """
RECOMMENDATIONS:
1. Address any critical issues before merging
2. Consider the warnings for code quality
3. Apply suggestions for cleaner code
"""
    
    return report


@tool
@register_tool(category=ToolCategory.CODE)
def suggest_tests(
    code: str,
    language: str = "python",
    test_framework: str = "pytest",
) -> str:
    """
    Suggest test cases for the given code.
    
    Use this tool to identify what tests should be written
    for a piece of code.
    
    Args:
        code: The code to generate tests for
        language: Programming language
        test_framework: Testing framework (pytest, jest, etc.)
        
    Returns:
        List of suggested test cases with descriptions
    """
    logger.debug("Suggesting tests", language=language, framework=test_framework)
    
    suggestions = []
    
    # Detect functions/methods to test
    if language.lower() in ['python', 'py']:
        import re
        functions = re.findall(r'def (\w+)\(([^)]*)\)', code)
        classes = re.findall(r'class (\w+)', code)
        
        for func_name, params in functions:
            if func_name.startswith('_') and not func_name.startswith('__'):
                continue  # Skip private functions
            
            suggestions.append(f"test_{func_name}_happy_path - Test normal operation")
            suggestions.append(f"test_{func_name}_empty_input - Test with empty/None input")
            suggestions.append(f"test_{func_name}_invalid_input - Test with invalid input")
            
            if 'raise' in code:
                suggestions.append(f"test_{func_name}_raises_exception - Test exception handling")
        
        for class_name in classes:
            suggestions.append(f"test_{class_name}_init - Test class initialization")
            suggestions.append(f"test_{class_name}_str_repr - Test string representation")
    
    # Check for async code
    if 'async def' in code:
        suggestions.append("Use pytest-asyncio for async function testing")
    
    # Check for database operations
    if 'session' in code.lower() or 'db' in code.lower():
        suggestions.append("Mock database session for unit tests")
        suggestions.append("Use fixtures for database test setup")
    
    # Check for API calls
    if 'request' in code.lower() or 'http' in code.lower():
        suggestions.append("Mock external API calls with responses library")
    
    report = f"""TEST SUGGESTIONS
================
Language: {language}
Framework: {test_framework}

SUGGESTED TEST CASES:
{chr(10).join(f'- {s}' for s in suggestions) if suggestions else '- No specific tests identified'}

GENERAL RECOMMENDATIONS:
1. Aim for >80% code coverage
2. Test edge cases and error conditions
3. Use fixtures for common test data
4. Mock external dependencies
5. Keep tests fast and independent

EXAMPLE TEST STRUCTURE ({test_framework}):
```{language}
{_get_test_template(language, test_framework)}
```
"""
    
    return report


@tool
@register_tool(category=ToolCategory.CODE)
def explain_code(
    code: str,
    language: str = "python",
    detail_level: str = "medium",
) -> str:
    """
    Explain what a piece of code does in plain language.
    
    Use this tool to understand unfamiliar code or to
    generate documentation for code.
    
    Args:
        code: The code to explain
        language: Programming language
        detail_level: How detailed - "brief", "medium", "detailed"
        
    Returns:
        Plain language explanation of the code
    """
    logger.debug("Explaining code", language=language, detail_level=detail_level)
    
    # This provides structure for the agent to fill in
    prompt = f"""
CODE EXPLANATION REQUEST
========================
Language: {language}
Detail Level: {detail_level}

CODE TO EXPLAIN:
```{language}
{code}
```

Please provide:
1. A {'brief one-sentence' if detail_level == 'brief' else 'detailed'} summary of what this code does
2. {'Key components and their purposes' if detail_level != 'brief' else ''}
3. {'Input/output description' if detail_level != 'brief' else ''}
4. {'Step-by-step walkthrough' if detail_level == 'detailed' else ''}
5. Any potential issues or improvements

Note: The agent will provide the actual explanation through reasoning.
"""
    
    return prompt


def _get_test_template(language: str, framework: str) -> str:
    """Get a test template for the given language and framework."""
    
    if language.lower() in ['python', 'py'] and framework == 'pytest':
        return '''import pytest
from your_module import your_function

class TestYourFunction:
    def test_happy_path(self):
        result = your_function(valid_input)
        assert result == expected_output
    
    def test_edge_case(self):
        result = your_function(edge_case_input)
        assert result == edge_case_output
    
    def test_raises_on_invalid(self):
        with pytest.raises(ValueError):
            your_function(invalid_input)'''
    
    elif language.lower() in ['javascript', 'js', 'typescript', 'ts']:
        return '''import { yourFunction } from './yourModule';

describe('yourFunction', () => {
  it('should handle valid input', () => {
    const result = yourFunction(validInput);
    expect(result).toBe(expectedOutput);
  });
  
  it('should throw on invalid input', () => {
    expect(() => yourFunction(invalidInput)).toThrow();
  });
});'''
    
    return "// Test template not available for this language"
