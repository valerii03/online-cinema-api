# GitHub setup

Create an empty GitHub repository named `online-cinema-api`, then run:

```bash
git remote add origin https://github.com/YOUR_USERNAME/online-cinema-api.git
git push -u origin main
git push -u origin develop
git push origin --all
```

For a task:

```bash
git checkout feature/user-registration
# make changes
git add .
git commit -m "feat(auth): add registration validation"
git push -u origin feature/user-registration
```

After changes reach `develop`, update an older branch with rebase:

```bash
git checkout develop
git pull origin develop
git checkout feature/shopping-cart
git rebase develop
git push --force-with-lease
```

Protect `main` and `develop` in GitHub Settings → Branches. Require pull requests, two approvals, resolved conversations and the `test` CI check.
