import json
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import sys
import os
from dotenv import load_dotenv
from analytics import (
    init_db,
    log_query,
    stats_summary,
    top_commands,
    export_queries_csv,
    search_queries,
    add_task_sql,
    list_tasks_sql,
    delete_task_sql,
    clear_tasks_sql,
    count_tasks_sql,
    rename_task_sql,
    find_tasks_sql,
)
#from telegram.ext.filters import filters
#from telegramext import Updater, CallbackContext

# Set your Telegram bot token via environment (.env)
load_dotenv()
TOKEN = os.getenv('TOKEN') or 'YOUR_TOKEN'

# JSON file where tasks will be stored
TASKS_FILE = 'tasks.json'

'''
# Load existing tasks from the JSON file (if it exists)
def load_tasks():
    try:
        with open(TASKS_FILE, 'r') as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []  # Return an empty list if the file does not exist or is empty


# Save tasks to the JSON file
def save_tasks(tasks):
    with open(TASKS_FILE, 'w') as file:
        json.dump(tasks, file, indent=4)


# Command handler for '/start' command
def start(update: Update, context: CallbackContext) -> None:
    update.message.reply_text(
        "Welcome! Send me a task, and I will save it for you.\n"
        "You can also view your tasks by typing /tasks."
    )


# Command handler for '/tasks' command to show saved tasks
def show_tasks(update: Update, context: CallbackContext) -> None:
    tasks = load_tasks()
    if tasks:
        task_list = "\n".join([f"{i + 1}. {task}" for i, task in enumerate(tasks)])
        update.message.reply_text(f"Your tasks:\n{task_list}")
    else:
        update.message.reply_text("You have no tasks yet.")


# Function to handle new tasks sent by the user
def add_task(update: Update, context: CallbackContext) -> None:
    task = update.message.text
    if task.startswith('/'):
        return  # Ignore commands

    tasks = load_tasks()
    tasks.append(task)
    save_tasks(tasks)

    update.message.reply_text(f"Task added: {task}")

'''

# Deprecated JSON-based storage retained for backward compatibility if needed
def getTasks():
    return {}

def saveTasks(tasks):
    pass

#prints the welcome message on the start of bot
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reply with welcome text and list supported commands; log the command."""
    newMessage = (
                "Welcome to taskManegerWPG_bot! \n"
                 + "type '/stop' - to stop the bot \n"
                  + "type '/add <yourTask>' - to add new task \n"
                  + "type '/delete <taskNumber>' - to delete a task \n"
                  + "type '/list' - to list all your tasks \n"
                 + "type '/help' - to view the list of available commands \n"
                 + "type '/clear' - to remove all tasks from your list \n"
                 + "type '/find <term>' - to search within your tasks \n"
                 + "type '/count' - to count your tasks \n"
                 + "type '/rename <taskNumber> <new text>' - to rename a task \n"
                 + "type '/stats' - to view usage statistics \n"
                 + "type '/search_queries <term>' - to search past queries \n"
                 + "type '/export_queries' - to export all queries as CSV"
                  )
    await update.message.reply_text(newMessage)
    # log command
    log_query(
        user_id=str(update.message.from_user.id),
        message=update.message.text or "/start",
        is_command=True,
        command="start",
        args=None,
    )


#stops the bot from responding to the new user's commands
async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Stop the bot's polling loop gracefully; log the command."""
    newMessage = ("Shutting down... \n"
                  + "You can press 'Stop' button to stop this bot from running"
                  )
    await update.message.reply_text(newMessage)

    if context.application:
        await context.application.stop()
    log_query(
        user_id=str(update.message.from_user.id),
        message=update.message.text or "/stop",
        is_command=True,
        command="stop",
        args=None,
    )

#adds new task
async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add a new task for the user using SQLite storage; log the command."""
    userID = str(update.message.from_user.id)
    newTask = " ".join(context.args)

    if not newTask:
        await update.message.reply_text("Please provide a task!")
        return

    add_task_sql(userID, newTask)

    await update.message.reply_text(f"Task added: {newTask}")
    log_query(
        user_id=userID,
        message=update.message.text or "/add",
        is_command=True,
        command="add",
        args=newTask,
    )



#deletes a specified task
async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete a task by its 1-based index; log the command."""
    userID = str(update.message.from_user.id)
    if count_tasks_sql(userID) == 0:
        await update.message.reply_text("You do not currently have any tasks in your list")
        return

    else:
        try:
            taskIndex = int(context.args[0])-1

            removedTask = delete_task_sql(userID, taskIndex + 1)
            if removedTask is None:
                await update.message.reply_text(f"Invalid task number: {taskIndex+1}")
            else:
                await update.message.reply_text(f"Removed task: {removedTask}")


        except:
            await update.message.reply_text("Something went wrong when deleting a task")
        finally:
            log_query(
                user_id=userID,
                message=update.message.text or "/delete",
                is_command=True,
                command="delete",
                args=" ".join(context.args) if context.args else None,
            )

#cleares all tasks for the current user
async def clearAll(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Clear all tasks for the user; log the command."""
    userID = str(update.message.from_user.id)
    deleted = clear_tasks_sql(userID)
    if deleted > 0:
        await update.message.reply_text("All tasks cleared")
    else:
        await update.message.reply_text("No active tasks to delete")
    log_query(
        user_id=userID,
        message=update.message.text or "/clear",
        is_command=True,
        command="clear",
        args=None,
    )

#lists al the current user's tasks
async def listTasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all tasks with 1-based numbering; log the command."""
    userID = str(update.message.from_user.id)
    tasks = list_tasks_sql(userID)
    if tasks:
        tasksList = ""
        for num, (_, text) in enumerate(tasks):
            tasksList += f"{num+1}. {text}" + "\n"
        await update.message.reply_text(f"Your tasks:\n{tasksList}")
    else:
        await update.message.reply_text("You have no tasks yet.")
    log_query(
        user_id=userID,
        message=update.message.text or "/list",
        is_command=True,
        command="list",
        args=None,
    )


#prints the list of available commands
async def help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show the list of supported commands; log the command."""
    newMessage = (
            "LIST OF AVAILABLE COMMANDS: \n"
            + "type '/stop' - to stop the bot \n"
            + "type '/add <yourTask>' - to add new task \n"
            + "type '/delete <taskNumber>' - to delete a task \n"
            + "type '/list' - to list all your tasks \n"
            + "type '/help' - to view the list of available commands \n"
            + "type '/clear' - to remove all tasks from your list \n"
            + "type '/find <term>' - to search within your tasks \n"
            + "type '/count' - to count your tasks \n"
            + "type '/rename <taskNumber> <new text>' - to rename a task \n"
            + "type '/stats' - to view usage statistics \n"
            + "type '/search_queries <term>' - to search past queries \n"
            + "type '/export_queries' - to export all queries as CSV"
    )
    await update.message.reply_text(newMessage)
    log_query(
        user_id=str(update.message.from_user.id),
        message=update.message.text or "/help",
        is_command=True,
        command="help",
        args=None,
    )

#prints the user's message (if not a command)
async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Echo handler for non-command text; log as a non-command query."""
    #newMessage = update.message.text
    newMessage = "you sent smth!"
    await update.message.reply_text(newMessage)
    log_query(
        user_id=str(update.message.from_user.id),
        message=update.message.text or newMessage,
        is_command=False,
        command=None,
        args=None,
    )


# search within user's tasks
async def find(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Search user's tasks for a term (case-insensitive); log the command."""
    userID = str(update.message.from_user.id)
    term = " ".join(context.args).strip()
    if not term:
        await update.message.reply_text("Please provide a search term.")
        return
    results = []
    for idx, (_, text) in enumerate(find_tasks_sql(userID, term)):
        results.append(f"{idx+1}. {text}")
    if results:
        await update.message.reply_text("Matched tasks:\n" + "\n".join(results))
    else:
        await update.message.reply_text("No matching tasks found.")
    log_query(user_id=userID, message=update.message.text or "/find", is_command=True, command="find", args=term)


async def count(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show the number of tasks the user currently has; log the command."""
    userID = str(update.message.from_user.id)
    total = count_tasks_sql(userID)
    await update.message.reply_text(f"You have {total} tasks.")
    log_query(user_id=userID, message=update.message.text or "/count", is_command=True, command="count", args=None)


async def rename(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rename a task by its 1-based index; log the command."""
    userID = str(update.message.from_user.id)
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /rename <taskNumber> <new text>")
        return
    try:
        index = int(context.args[0]) - 1
    except ValueError:
        await update.message.reply_text("First argument must be a task number.")
        return
    new_text = " ".join(context.args[1:]).strip()
    if not new_text:
        await update.message.reply_text("New text cannot be empty.")
        return
    ok = rename_task_sql(userID, index + 1, new_text)
    if not ok:
        await update.message.reply_text("Invalid task number.")
        return
    await update.message.reply_text(f"Task {index+1} renamed to: {new_text}")
    log_query(user_id=userID, message=update.message.text or "/rename", is_command=True, command="rename", args=new_text)


# analytics commands
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Display usage statistics derived from the queries table; log the command."""
    total, commands_cnt, unique_users = stats_summary()
    top = top_commands().to_string(index=False) if commands_cnt > 0 else "No commands yet."
    msg = (
        "Usage statistics:\n"
        + f"Total queries: {total}\n"
        + f"Command count: {commands_cnt}\n"
        + f"Unique users: {unique_users}\n\n"
        + "Top commands:\n"
        + top
    )
    await update.message.reply_text(msg)
    log_query(user_id=str(update.message.from_user.id), message=update.message.text or "/stats", is_command=True, command="stats", args=None)


async def export_queries(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Export all queries to a CSV and send file or path; log the command."""
    path = export_queries_csv("queries_export.csv")
    try:
        with open(path, "rb") as f:
            await update.message.reply_document(document=f, filename=path)
    except Exception:
        await update.message.reply_text(f"Exported to: {path}")
    log_query(user_id=str(update.message.from_user.id), message=update.message.text or "/export_queries", is_command=True, command="export_queries", args=None)


async def search_db(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Search past queries/messages in SQLite and show recent matches; log the command."""
    term = " ".join(context.args).strip()
    if not term:
        await update.message.reply_text("Please provide a search term.")
        return
    df = search_queries(term)
    if df.empty:
        await update.message.reply_text("No results.")
    else:
        rows = []
        for _, r in df.iterrows():
            rows.append(f"[{r['ts']}] {r['user_id']}: {r['message']}")
        await update.message.reply_text("\n".join(rows))
    log_query(user_id=str(update.message.from_user.id), message=update.message.text or "/search_queries", is_command=True, command="search_queries", args=term)



# Main function to set up the bot
def main():

    '''
    # Create an Updater object and pass the bot token
    updater = Updater(TOKEN)

    # Register handlers
    dispatcher = updater.dispatcher
    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CommandHandler("tasks", show_tasks))
    dispatcher.add_handler(MessageHandler(filters.text & ~filters.command, add_task))

    # Start polling to listen for messages
    updater.start_polling()

    # Run the bot until it is interrupted (Ctrl+C)
    updater.idle()
    '''


    init_db()
    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stop", stop))
    application.add_handler(CommandHandler("add", add))
    application.add_handler(CommandHandler("delete", delete))
    application.add_handler(CommandHandler("list", listTasks))
    application.add_handler(CommandHandler("help", help))
    application.add_handler(CommandHandler("clear", clearAll))
    application.add_handler(CommandHandler("find", find))
    application.add_handler(CommandHandler("count", count))
    application.add_handler(CommandHandler("rename", rename))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("export_queries", export_queries))
    application.add_handler(CommandHandler("search_queries", search_db))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

    application.run_polling()


if __name__ == '__main__':
    main()
