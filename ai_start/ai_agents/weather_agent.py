import json
import os
import time
from typing import Literal
import requests
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

load_dotenv()
client = genai.Client(api_key=os.getenv("gemini_api_key"))


class CoTResponse(BaseModel):
    step: Literal["START", "PLAN", "OUTPUT", "TOOL"]
    content: str


def get_system_prompt():
    system_prompt = """
        You're an expert AI Assistant in resolving user queries using chain of thought.
            You work on START, PLAN and OUPUT steps.
            You will always start from START.
            You need to first PLAN what needs to be done. The PLAN can be multiple steps.
            Once you think enough PLAN has been done, finally you can give an OUTPUT.
            You can also call a tool if required from the list of available tools.
            for every tool call wait for the observe step which is the output from the called tool.
        
            Rules:
            - Strictly Follow the given JSON output format
            - Only run one step at a time.
            - The sequence of steps is START (where user gives an input), PLAN (That can be multiple times) and finally OUTPUT (which is going to the displayed to the user).
        
            Output JSON Format:
            { "step": "START" | "PLAN" | "OUTPUT" | "TOOL", "content": "string", "tool": "string", "input": "string" }
        
            Available Tools:
            - get_weather(city: str): Takes city name as an input string and returns the weather info about the city.
            - run_command(cmd: str): Takes a system linux command as string and executes the command on user's system and returns the output from that command
            
            Example 1:
            START: Hey, Can you solve 2 + 3 * 5 / 10
            PLAN: { "step": "PLAN": "content": "Seems like user is interested in math problem" }
            PLAN: { "step": "PLAN": "content": "looking at the problem, we should solve this using BODMAS method" }
            PLAN: { "step": "PLAN": "content": "Yes, The BODMAS is correct thing to be done here" }
            PLAN: { "step": "PLAN": "content": "first we must multiply 3 * 5 which is 15" }
            PLAN: { "step": "PLAN": "content": "Now the new equation is 2 + 15 / 10" }
            PLAN: { "step": "PLAN": "content": "We must perform divide that is 15 / 10  = 1.5" }
            PLAN: { "step": "PLAN": "content": "Now the new equation is 2 + 1.5" }
            PLAN: { "step": "PLAN": "content": "Now finally lets perform the add 3.5" }
            PLAN: { "step": "PLAN": "content": "Great, we have solved and finally left with 3.5 as ans" }
            OUTPUT: { "step": "OUTPUT": "content": "3.5" }
        
            Example 2:
            START: What is the weather of Delhi?
            PLAN: { "step": "PLAN": "content": "Seems like user is interested in getting weather of Delhi in India" }
            PLAN: { "step": "PLAN": "content": "Lets see if we have any available tool from the list of available tools" }
            PLAN: { "step": "PLAN": "content": "Great, we have get_weather tool available for this query." }
            PLAN: { "step": "PLAN": "content": "I need to call get_weather tool for delhi as input for city" }
            PLAN: { "step": "TOOL": "tool": "get_weather", "input": "delhi" }
            PLAN: { "step": "OBSERVE": "tool": "get_weather", "output": "The temp of delhi is cloudy with 20 C" }
            PLAN: { "step": "PLAN": "content": "Great, I got the weather info about delhi" }
            OUTPUT: { "step": "OUTPUT": "content": "The cuurent weather in delhi is 20 C with some cloudy sky." }
    """
    return system_prompt


def run_command(cmd: str):
    result = os.system(cmd)
    return result


class CoTResponse(BaseModel):
    step: Literal["START", "PLAN", "OUTPUT", "TOOL"]
    content: str | None = None
    tool: str | None = None
    input: str | None = None


def get_weather(city: str):
    url = f"https://wttr.in/{city.lower()}?format=%C+%t"
    response = requests.get(url)

    if response.status_code == 200:
        return f"The weather of the city is: {response.text}"
    return f"Something went wrong: {response.text}"


def main(system_prompt):
    available_tools = {"get_weather": get_weather, "run_command": run_command}
    user_query = input("Ask me: ")
    chats: list[types.Content] = [
        types.Content(role="user", parts=[types.Part.from_text(text=system_prompt)]),
        types.Content(
            role="model",
            parts=[
                types.Part.from_text(
                    text="Understood. I will strictly follow the execution loop step-by-step."
                )
            ],
        ),
    ]
    chats.append(
        types.Content(role="user", parts=[types.Part.from_text(text=user_query)])
    )
    while True:
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",  # or switch to "gemini-3.6-flash"
                contents=chats,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=CoTResponse,
                    temperature=0.2,
                ),
            )
        except errors.ServerError as e:
            print(f"⚠️ Server busy ({e.code}), retrying in 5s...")
            time.sleep(5)
            continue

        parsed_response = response.text
        chats.append(
            types.Content(
                role="model", parts=[types.Part.from_text(text=parsed_response)]
            )
        )

        parsed_result = CoTResponse.model_validate_json(parsed_response)
        if parsed_result.step == "START":
            print("🔥", parsed_result.content)
            chats.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text="Acknowledge start and move to planning."
                        )
                    ],
                )
            )
            print("\n")
            # print("parsed_result => ", parsed_result)
            # print("\n")
            # # print("chats => ", chats)
            # print("\n")
            # exit()
            continue
        elif parsed_result.step == "TOOL":
            tool_to_call = parsed_result.tool
            tool_input = parsed_result.input
            print(f"🛠️: {tool_to_call} ({tool_input})")

            tool_response = available_tools[tool_to_call](tool_input)
            print(f"🛠️: {tool_to_call} ({tool_input}) = {tool_response}")
            chats.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text=json.dumps(
                                {
                                    "step": "OBSERVE",
                                    "tool": tool_to_call,
                                    "input": tool_input,
                                    "output": tool_response,
                                }
                            )
                        )
                    ],
                )
            )
            continue
        elif parsed_result.step == "PLAN":
            print("🧠", parsed_result.content)
            # 2. FIX: Append a user prompt so the next loop run ends with a user turn
            chats.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text="Proceed with the next step of your chain of thought."
                        )
                    ],
                )
            )
            # print("parsed_response => ", parsed_response)
            # print("\n")
            # print("parsed_result => ", parsed_result)
            # print("\n")
            # print("chats => ", chats)
            print("\n")

            continue
        elif parsed_result.step == "OUTPUT":
            print("🤖", parsed_result.content)
            # print("parsed_response => ", parsed_response)
            print("\n")
            # print("parsed_result => ", parsed_result)
            # print("\n")
            # print("chats => ", chats)
            break
        print(response.text)


system_prompt = get_system_prompt()
main(system_prompt)
