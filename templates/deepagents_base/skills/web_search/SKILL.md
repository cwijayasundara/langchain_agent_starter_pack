---
name: Web Search
description: Search the web for current information, news, documentation, and answers to questions.
version: 1.0.0
tags:
  - search
  - web
  - research
  - information
triggers:
  - search
  - look up
  - find online
  - google
  - what is
  - who is
  - latest news
  - current
priority: 10
author: LangChain Starter Pack
---

Use this skill when the user needs current information from the web that may not be in your training data.

## When to Use

- Questions about current events or recent news
- Looking up specific facts, statistics, or data
- Finding documentation or tutorials
- Researching topics that require up-to-date information
- Verifying claims or statements

## How to Search Effectively

1. **Formulate clear queries**: Convert the user's question into a search-friendly query
2. **Use specific terms**: Include relevant keywords and exclude ambiguous terms
3. **Add context**: Include year, location, or domain when relevant
4. **Iterate if needed**: If initial results aren't helpful, try alternative queries

## Response Format

After searching, provide:
1. A direct answer to the user's question
2. Key supporting facts from the search results
3. Source attribution when appropriate
4. Any caveats about information currency or reliability

## Limitations

- Cannot access paywalled content
- Results may be outdated by the time of response
- Some topics may have biased or unreliable sources
- Always verify critical information from multiple sources

```example
User: What are the latest developments in quantum computing?

Agent: I'll search for recent quantum computing developments.

[Searches: "quantum computing breakthroughs 2024"]

Based on my search, here are the key recent developments:

1. **Error Correction Advances**: IBM and Google have made progress on quantum error correction...
2. **New Qubit Records**: Recent experiments have achieved longer coherence times...
3. **Practical Applications**: Companies are exploring quantum optimization for logistics...

Sources: Nature, MIT Technology Review, IBM Research Blog
```

```example
User: Who won the Nobel Prize in Physics this year?

Agent: Let me search for the current year's Nobel Prize in Physics winner.

[Searches: "Nobel Prize Physics 2024 winner"]

The 2024 Nobel Prize in Physics was awarded to [names] for their work on [topic].

The Nobel Committee cited their contributions to...

Source: NobelPrize.org
```