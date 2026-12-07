# Releasing KBWarrior

The version number lives in one place: `VERSION` in `kbwarrior.py`.
Change it, add a note to `CHANGELOG.md`, then follow the steps below.

## 1. Put it on GitHub

1. Create an empty repository on github.com (no README, no license; they already exist here).
2. In the project folder:

```
git init
git add .
git commit -m "KBWarrior 1.1.0"
git branch -M main
git remote add origin https://github.com/Harveeeyy/KBWarrior.git
git push -u origin main
git tag v1.1.0
git push origin v1.1.0
```

3. On GitHub, open **Releases > Draft a new release**, choose the `v1.1.0` tag and
   paste the matching section of `CHANGELOG.md`.
4. The `[project.urls]` block in `pyproject.toml` already points at the repository.

People can now install straight from GitHub:

```
pip install git+https://github.com/Harveeeyy/KBWarrior
```

## 2. Publish to PyPI (so `pip install kbwarrior` works)

1. Make accounts at https://pypi.org and https://test.pypi.org and turn on
   two-factor authentication.
2. Create an API token on each site (Account settings > API tokens).
3. Build the package:

```
python -m pip install --upgrade build twine
python -m build
python -m twine check dist/*
```

4. Try it on TestPyPI first (username is `__token__`, password is the token):

```
python -m twine upload --repository testpypi dist/*
python -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple kbwarrior
```

5. If that works, upload for real:

```
python -m twine upload dist/*
```

Notes:

- PyPI never lets you replace an uploaded version. To fix anything, bump the
  version and upload again.
- Delete the `dist/` folder before each new build so old files aren't uploaded again.
- Never commit your API tokens to the repository.

## 3. Before each release

- Run the game through every screen on at least Windows, and ideally Linux or macOS.
- Check `python -m build` and `twine check dist/*` pass.
