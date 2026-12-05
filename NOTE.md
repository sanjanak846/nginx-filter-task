# Security Testing – Results and Analysis

### 1. Allowed and Blocked Requests
Normal website requests, homepage access, search requests and valid login attempts were allowed with HTTP 200. Sensitive scanner paths and suspicious user agents such as SQLMap and Nikto were blocked with HTTP 403. Repeated login attempts were restricted using HTTP 429 rate limiting.

### 2. False Positives
During testing, the genuine search phrase `union select committee` received HTTP 403. This indicates that the current SQL filtering rule can incorrectly block legitimate requests.

### 3. Limitations
The pattern `UNION/**/SELECT` passed through the current filter with HTTP 200. This demonstrates that simple keyword-based filtering can be bypassed and is not sufficient for complete SQL injection protection.

### 4. Improvements
In the future, I would integrate ModSecurity with OWASP Core Rule Set, improve SQL injection detection, reduce false positives, strengthen logging and introduce advanced security monitoring.