# Google Keep Notes Importer

This script automates the creation of Google Keep notes from a local `notes.json` file. It leverages the Playwright library to connect to a running instance of Google Chrome, bypassing the need for automated logins and avoiding bot detection. This method allows the script to work seamlessly with your pre-authenticated Google session.

## Features

- **Bulk Import:** Creates multiple Google Keep notes from a structured JSON file.
- **Authentication Bypass:** Connects to a manually-launched Chrome instance to use your existing login session, making it highly reliable.
- **Rich Formatting:** Populates the note's title and body, and uses keyboard shortcuts to add **bold** labels (`Source:`, `HN comments:`) and a final hashtag.
- **Robust Automation:** Intelligently handles the UI differences between creating the very first note on a clean page and creating subsequent notes.

## Requirements

- Python 3.8+
- Google Chrome browser
- An active Google account, logged into the Chrome profile you intend to use.

## Setup Instructions

1.  **Clone the Repository**
    Clone or download the project files to your local machine.

2.  **Create a Virtual Environment**
    It is highly recommended to use a virtual environment to manage dependencies.

    ```bash
    # Create the virtual environment
    python -m venv venv
    ```

3.  **Activate the Virtual Environment**

    - **macOS / Linux:**
        ```bash
        source venv/bin/activate
        ```
    - **Windows:**
        ```bash
        .\venv\Scripts\activate
        ```

4.  **Install Dependencies**
    Install the required Python packages using the `requirements.txt` file.

    ```bash
    pip install -r requirements.txt
    ```
    This will install `playwright` and `python-dotenv`.

5.  **Prepare Your Notes**
    Create or edit the `notes.json` file. It should contain a list of note objects, each with the following structure:

    ```json
    [
      {
        "id": "01",
        "title": "Title for the first note",
        "body": "Body content for the first note.",
        "source": "https://example.com/source1",
        "tag": "project-alpha",
        "HN_comments": "https://example.com/comments1"
      },
      {
        "id": "02",
        "title": "Title for the second note",
        "body": "Body content for the second note.",
        "source": "https://example.com/source2",
        "tag": "project-beta",
        "HN_comments": "https://example.com/comments2"
      }
    ]
    ```

## How to Use

Running the script is a two-step process: you must first launch Chrome with a special flag, and then run the Python script in a separate terminal.

#### Step 1: Launch Chrome with Remote Debugging

Open a terminal window and run the command appropriate for your operating system. This command tells Chrome to open a "remote debugging" port that Playwright can connect to.

It also specifies a `--user-data-dir` to create a new, clean Chrome profile for this task, which prevents interference with your main browsing session.

- **macOS:**
    ```bash
    /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir=$(pwd)/chrome-debug-profile
    ```

- **Windows:**
    ```powershell
    & "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="$pwd\chrome-debug-profile"
    ```
    *(Note: Your path to `chrome.exe` may vary.)*

- **Linux:**
    ```bash
    google-chrome --remote-debugging-port=9222 --user-data-dir=$(pwd)/chrome-debug-profile
    ```

After running this command, a new Chrome window will open. **Manually navigate to `https://keep.google.com` and ensure you are logged in.** Leave this Chrome window and terminal open.

#### Step 2: Run the Python Script

Open a **new, second terminal window**. Make sure your virtual environment is activated. Run the script, passing the path to your JSON file as an argument.

```bash
python notes_importer.py notes.json
```

The script will connect to the running Chrome instance, navigate to Google Keep if necessary, and begin creating the notes one by one.

### Example Workflow

1.  **Terminal 1:**
    ```bash
    # Launch Chrome
    $ /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir=$(pwd)/chrome-debug-profile
    # A new Chrome window opens. Log into Google Keep.
    ```

2.  **Terminal 2:**
    ```bash
    # Activate environment
    $ source venv/bin/activate

    # Run the script
    $ python notes_importer.py notes.json
    ```

3.  **Expected Output in Terminal 2:**
    ```
    Found 2 notes to import from 'notes.json'.
    ✅ Successfully connected to the running Chrome instance.
    Navigating to Google Keep...
    Waiting for UI to be ready with selector: 'div:text-is("Take a note…")'
    ✅ Google Keep UI is ready.

    Processing first note...
    --- Creating FIRST note: 'Hosting a WebSite on a Disposable Vape' ---
       (Clicking initial note box with selector: 'div:has(> div:text-is("Take a note…"))')
       (Full editor activated)
    -> Note 'Hosting a WebSite on a Disposable Vape' created successfully.

    Processing note 2/2...
    --- Creating note: 'Example Note 2' ---
       (New note editor opened)
       (Corrected stray 'c' character from shortcut)
    -> Note 'Example Note 2' created successfully.


    --- Import Complete ---
    Successfully created: 2 notes
      - Hosting a WebSite on a Disposable Vape
      - Example Note 2

    Failed to create: 0 notes

    Script finished. The browser remains open.
    ```

## Troubleshooting

- **Error: `Failed to connect to browser.`**
    This means the script could not find a Chrome instance listening on `localhost:9222`. Ensure you have successfully completed **Step 1** and that the Chrome window and its original terminal are still open.

- **Notes are created with incorrect formatting:**
    Google Keep may occasionally change its UI or keyboard shortcuts. The script relies on standard shortcuts like `Cmd/Ctrl + B` for bold and `Tab` to navigate. If these fail, the script's `fill_and_save_note_editor` function may need to be updated.
