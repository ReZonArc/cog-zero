---
name: github
type: action
version: 1.0.0
agent: Agent
triggers:
- github
- git
- repository
- pull request
- pr
- issue
- commit
---

# GitHub Automation Guidelines

Guidelines for automated GitHub operations including issue resolution, PR creation, and repository management.

## Best Practices

1. **Always Check Status**: Verify repository state before making changes
2. **Atomic Commits**: Make focused, single-purpose commits
3. **Clear Messages**: Write descriptive commit messages and PR descriptions
4. **Test Before Push**: Verify changes work before pushing
5. **Branch Strategy**: Use feature branches for all changes

## Issue Resolution Process

1. **Analyze Issue**: Understand the problem thoroughly
2. **Create Branch**: Create a feature branch for the fix
3. **Implement Fix**: Make necessary code changes
4. **Test Changes**: Verify the fix works
5. **Create PR**: Submit pull request with clear description
6. **Link Issue**: Reference the issue in PR description

## PR Creation Guidelines

### Title Format
- Use clear, descriptive titles
- Include issue number if applicable
- Example: "Fix: Resolve memory leak in agent loop (#123)"

### Description Template
```
## Description
Brief description of changes

## Changes Made
- List of specific changes
- Each change on its own line

## Testing
How the changes were tested

## Related Issues
Closes #123
```

## Git Commands Reference

### Branch Management
```bash
git checkout -b feature/branch-name
git branch -a
git branch -d branch-name
```

### Commit and Push
```bash
git add .
git commit -m "descriptive message"
git push origin branch-name
```

### Pull Requests
```bash
gh pr create --title "Title" --body "Description"
gh pr list
gh pr view 123
```

## Automation Safety

- Always review changes before committing
- Use dry-run when available
- Verify branch before pushing
- Check for conflicts before merging
- Maintain clean commit history

