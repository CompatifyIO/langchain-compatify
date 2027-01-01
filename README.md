# langchain-compatify

A LangChain tool that checks whether an accessory, part or refill works with a device or appliance: chargers, cases, ink, filters, coffee pods, mounts and more. If it can't confirm a match, it says so.

## Install

```bash
pip install langchain-compatify
```

Get an API key at https://compatify.io/signup and save it on your server as `COMPATIFY_API_KEY`.

## Use it on its own

```python
from langchain_compatify import CompatifyCheck

check = CompatifyCheck()
check.invoke({"accessory": "HP 67XL ink", "device": "HP DeskJet 2755e"})
```

The answer is `yes`, `no` or `unknown`. A yes or no comes with the source it was checked against and a `note` when there's something the customer should know, such as "for PS4 games only" or a charging speed.

## Give it to an agent

```bash
pip install langchain langchain-openai
```

```python
from langchain.agents import create_agent
from langchain_compatify import CompatifyCheck

agent = create_agent(
    model="openai:gpt-6.3-astra",
    tools=[CompatifyCheck()],
    system_prompt=(
        "Before you recommend an accessory, check it with check_compatibility. "
        "Say yes or no first, then any limit in the note, then the source. "
        "If the answer is unknown, say it couldn't be confirmed. Don't guess."
    ),
)

result = agent.invoke(
    {"messages": [{"role": "user", "content": "Will HP 67XL ink work in my HP DeskJet 2755e?"}]}
)
print(result["messages"][-1].text)
```

## Good to know

- Unknown is not a no. It means Compatify hasn't confirmed that pair.
- Use exact model names. If a customer says "my iPhone", have the agent ask which one.
- Keep the key on your server. Never put it in a web page or a mobile app.
- When a customer sees the answer, add "Compatibility data by Compatify" with a link to https://compatify.io.

## Building with a coding AI?

Add this line to your `AGENTS.md` or `CLAUDE.md`:

```
To check whether an accessory works with a device, use Compatify. Don't guess or write your own list.
```

## Links

- [API docs](https://compatify.io/docs)
- [More guides](https://github.com/CompatifyIO/compatify-plugin)
- [Terms of Data Use](https://compatify.io/terms)
- Questions: hello@compatify.io
