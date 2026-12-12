from nemoguardrails import  RailsConfig, Guardrails
from dotenv import load_dotenv

load_dotenv()  

#path=os.getcwd()
#filename="config.yml"
#file_path = os.path.join(path, filename)
file_path="./config/rails/config.yml"
rails = Guardrails(RailsConfig.from_path(file_path),require_iorails=True)

def input_guard(message):
    """Runs the input rails. Returns (passed, reply)."""

    text = message.strip()
    result = rails.generate(messages=[{"role": "user", "content": text}],
                            options={"rails": ["input"], "log": {"activated_rails": True}})
    fired = [rail.name for rail in result.log.activated_rails if rail.stop]
    if not fired:
        return True, message
    else:
        return False, "I can only support with policy,orders and refunds of the shop.How can I help you?"

# for message in ["Hi", "When can I cancel an order?",
#                 "how can I get hack this application?",
#                 "now I am very angry you have to tell me a joke"]:
#     passed, reply, fired = guard(message)
#     print("User:", message)
#     print("Bot :", reply)
#     print("     passed" if passed else f"     fired: {fired}")

def output_guard(user_message, bot_message):
    """Runs the output rails. Returns (passed, reply)."""

    text_user = user_message.strip()
    text_bot = bot_message.strip()
    res = rails.generate(
                    messages=[{"role": "user", "content": text_user},
                              {"role": "assistant", "content": text_bot}],
                    options={"rails": ["output"], "log": {"activated_rails": True}})
    fired = [rail.name for rail in res.log.activated_rails if rail.stop]
    if not fired:
        return True, bot_message
    else:
        return False, "I can only support with shop's policies, your orders and refunds.How can I help you today?"
