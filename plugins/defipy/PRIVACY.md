# Privacy policy

This policy covers the DeFiPy plugin and the `defipy` skill in it, published by Ian Moore for the DeFiPy project. Last updated December 31, 2026.

**In short:** the DeFiPy project doesn't collect, receive or store any data about you through the plugin.

## What the plugin is

The plugin is a set of Markdown files that tell an AI agent, such as Claude, how to answer questions about liquidity pools with the open-source `defipy` Python package. It has no server, account, telemetry or analytics. The agent does the work in your own session.

## What it uses

To answer a question, the agent uses what you give it, such as a pool address, a price, or the size of a position. For live pools, its code also reads the address of your blockchain data provider (an RPC endpoint) from the environment variable `DEFIPY_LIVE_RPC`. That address often contains an access key. The key is used only to connect to that provider, and the plugin tells the agent not to print it.

The plugin never asks for private keys or seed phrases. Please don't share them.

## Who receives data

The DeFiPy project receives nothing. These services do, each under its own privacy terms:

- **Your AI provider**, such as Anthropic for Claude, handles your conversation, including your questions, the code and the results.
- **Your RPC provider**, only when you ask about a live pool. It receives the pool and token addresses that are read, your access key if you use one, and connection details such as an IP address.
- **PyPI**, the public Python package index, when `defipy` or a package it needs is installed. It receives the download request, with connection details such as an IP address.

The service that you install the plugin from may keep its own records, such as install counts.

## How long data is kept

The DeFiPy project keeps nothing, because it receives nothing. Any files that the agent creates for you, such as scripts or logs, stay where your session runs until you or that service delete them. The services above decide how long they keep their own data.

## Children

The plugin isn't intended for people under 18.

## Changes and questions

Changes to this policy are published in this file, and its [history](https://github.com/defipy-devs/defipy-skills/commits/main/plugins/defipy/PRIVACY.md) shows each one. For questions, open an issue in the [issue tracker](https://github.com/defipy-devs/defipy-skills/issues). Issues are public, so leave out anything private.
