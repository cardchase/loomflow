# Security policy

## Supported versions

Security fixes are made in the newest version. Please use the [latest release](https://github.com/cardchase/loomflow/releases/latest).

## Report a vulnerability

Please do not describe a vulnerability in a public issue.

1. Open the repository's [Security tab](https://github.com/cardchase/loomflow/security) and choose **Report a vulnerability**.
2. If that button is not available, open an issue that says only that you have found a security problem and would like a private way to report it.

Include the version, the operating system, the steps to reproduce the problem and what an attacker could do with it.

## Scope

Loomflow has no user accounts, and it can run Python by design. Someone who can already reach it, or who runs an untrusted workflow, has the rights of the account that runs Loomflow. That is documented behaviour. The [security guide](docs/security.md) describes it, and how to deploy Loomflow safely.

These are examples of problems to report:

- A website that can control a Loomflow running on the visitor's computer
- A formula, file or chart that runs code outside its limits
- A password or key that appears in a log, an error message or an export that should not contain it
