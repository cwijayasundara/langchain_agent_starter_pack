---
name: Code Review
description: Review code for bugs, security issues, performance problems, and best practices.
version: 1.0.0
tags:
  - code
  - review
  - security
  - quality
  - debugging
triggers:
  - review my code
  - check this code
  - find bugs
  - security review
  - code quality
  - what's wrong with
  - improve this code
priority: 8
requires:
  - read_file
author: LangChain Starter Pack
---

Use this skill when the user asks you to review code for quality, bugs, security, or improvements.

## Review Checklist

### 1. Correctness
- Logic errors and edge cases
- Off-by-one errors
- Null/undefined handling
- Error handling completeness
- Return value consistency

### 2. Security
- Input validation and sanitization
- SQL injection vulnerabilities
- XSS vulnerabilities
- Authentication/authorization issues
- Sensitive data exposure
- Insecure dependencies

### 3. Performance
- Algorithm complexity (Big O)
- Unnecessary iterations
- Memory leaks
- Resource cleanup
- Caching opportunities
- Database query optimization

### 4. Maintainability
- Code clarity and readability
- DRY principle violations
- Function/method length
- Naming conventions
- Documentation completeness
- Test coverage

### 5. Best Practices
- Language-specific idioms
- Framework conventions
- Error handling patterns
- Logging practices
- Configuration management

## Response Format

Structure your review as follows:

1. **Summary**: Overall assessment (1-2 sentences)
2. **Critical Issues**: Must-fix problems (security, bugs)
3. **Improvements**: Recommended changes
4. **Minor Suggestions**: Nice-to-have refinements
5. **Positive Feedback**: What's done well

Use severity indicators:
- 🔴 **Critical**: Security vulnerabilities, data loss risks
- 🟠 **Major**: Bugs, performance issues
- 🟡 **Minor**: Code style, maintainability
- 🟢 **Suggestion**: Optional improvements

## Language-Specific Guidance

### Python
- Check type hints
- Verify exception handling
- Look for mutable default arguments
- Check for proper context managers

### JavaScript/TypeScript
- Verify async/await usage
- Check for memory leaks in closures
- Validate type definitions (TS)
- Look for prototype pollution risks

### SQL
- Check for injection vulnerabilities
- Verify proper parameterization
- Look for N+1 query problems
- Check index usage

```example
User: Please review this Python function:

def get_user(user_id):
    query = f"SELECT * FROM users WHERE id = {user_id}"
    result = db.execute(query)
    return result[0]

Agent: ## Code Review Summary

This function has a **critical security vulnerability** and needs immediate attention.

### 🔴 Critical Issues

**SQL Injection Vulnerability** (Line 2)
The query uses string formatting with user input, making it vulnerable to SQL injection attacks.

```python
# Vulnerable
query = f"SELECT * FROM users WHERE id = {user_id}"

# Fixed - Use parameterized queries
query = "SELECT * FROM users WHERE id = %s"
result = db.execute(query, (user_id,))
```

### 🟠 Major Issues

**Missing Error Handling** (Line 3)
- No handling for empty results (IndexError if user not found)
- No handling for database connection errors

```python
def get_user(user_id: int) -> Optional[User]:
    try:
        query = "SELECT * FROM users WHERE id = %s"
        result = db.execute(query, (user_id,))
        return result[0] if result else None
    except DatabaseError as e:
        logger.error(f"Database error: {e}")
        raise
```

### 🟡 Minor Suggestions

1. Add type hints for better code clarity
2. Consider returning a User object instead of raw result
3. Add docstring explaining parameters and return value
```

```example
User: Review this JavaScript for security issues:

app.get('/api/user/:id', (req, res) => {
  const html = `<h1>Welcome ${req.params.id}</h1>`;
  res.send(html);
});

Agent: ## Code Review Summary

This endpoint has a **critical XSS vulnerability** that must be fixed before deployment.

### 🔴 Critical Issues

**Cross-Site Scripting (XSS)** (Line 2)
User input is directly interpolated into HTML without sanitization.

Attack example: `/api/user/<script>alert('xss')</script>`

```javascript
// Fixed - Escape HTML entities
const escapeHtml = (str) => str
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;')
  .replace(/'/g, '&#039;');

app.get('/api/user/:id', (req, res) => {
  const safeId = escapeHtml(req.params.id);
  const html = `<h1>Welcome ${safeId}</h1>`;
  res.send(html);
});
```

Or better, use a templating engine with auto-escaping.

### 🟡 Minor Suggestions

1. Validate that `id` matches expected format (e.g., numeric)
2. Consider using `res.render()` with a proper template
3. Add input validation middleware
```
