import asyncio
import json
import os
import argparse
import sys
from pathlib import Path
from dotenv import load_dotenv
from playwright.async_api import async_playwright, Page, Error

# Load environment variables from .env file
load_dotenv()

# Determine the correct modifier key (Command for macOS, Control for Win/Linux)
# Playwright uses 'Meta' for the Command key on macOS.
MODIFIER_KEY = "Meta" if sys.platform == "darwin" else "Control"

async def fill_and_save_note_editor(page: Page, note_data: dict):
    """A helper function to fill the active note editor with conditional logic for missing fields and improved tagging."""
    # The cursor is in the body by default. Move focus to the title field.
    await page.keyboard.press('Shift+Tab')
    await page.keyboard.type(note_data['title'], delay=50)

    # Move focus back to the body
    await page.keyboard.press('Tab')
    
    # --- IMPROVEMENT 1: Conditionally type the body content ---
    # Only type the body and add newlines if the body field is not empty.
    if note_data.get('body'):
        await page.keyboard.type(note_data['body'], delay=20)
        await page.keyboard.press('Enter')
        await page.keyboard.press('Enter')

    # Add "source" field (assuming this field is always present)
    await page.keyboard.press(f'{MODIFIER_KEY}+B')
    await page.keyboard.type('Source: ')
    await page.keyboard.press(f'{MODIFIER_KEY}+\\')
    await page.keyboard.type(note_data['source'])
    await page.keyboard.press('Enter')
    await page.keyboard.press('Enter')
    
    # --- IMPROVEMENT 2: Conditionally add "HN_comments" field ---
    # Only add this section if the 'HN_comments' key exists and has a value.
    if note_data.get('HN_comments'):
        await page.keyboard.press(f'{MODIFIER_KEY}+B')
        await page.keyboard.type('HN comments: ')
        await page.keyboard.press(f'{MODIFIER_KEY}+\\')
        await page.keyboard.type(note_data['HN_comments'])
        await page.keyboard.press('Enter')
        await page.keyboard.press('Enter')

    # --- IMPROVEMENT 3: Interactive tag creation ---
    # This new process ensures the tag is properly recognized by Google Keep.
    tag_text = note_data.get('tag')
    if tag_text:
        print(f"   (Applying tag: #{tag_text})")
        # 1. Type the tag with a hashtag to trigger the suggestions menu.
        await page.keyboard.type(f"#{tag_text}")
        
        # 2. Wait for the tag suggestion option to appear in the UI.
        tag_option_selector = f'div[role="option"]:has-text("{tag_text}")'
        try:
            await page.wait_for_selector(tag_option_selector, state="visible", timeout=5000)
            print("   (Tag suggestion appeared)")
            
            # Press Tab to set the selection from the menu.
            await page.keyboard.press('Tab')
            # 3. Press Enter to confirm the selection from the menu.
            await page.keyboard.press('Enter')
            
            # 4. Give the UI a moment to process the tag selection.
            await page.wait_for_timeout(500)
        except Error:
            print(f"   (Warning: Tag suggestion menu for '#{tag_text}' did not appear. Tag will be plain text.)")
            # If the menu doesn't appear, we just leave the text as is and move on.

    # Save and close the note
    await page.keyboard.press(f'{MODIFIER_KEY}+Enter')
    
    # Wait for the UI to settle after saving
    await page.wait_for_timeout(2000)


async def create_first_keep_note(page: Page, note_data: dict):
    """Handles the creation of the very first note by clicking the initial input box."""
    print(f"--- Creating FIRST note: '{note_data['title']}' ---")
    try:
        initial_editor_selector = 'div:has(> div:text-is("Take a note…"))'
        print(f"   (Clicking initial note box with selector: '{initial_editor_selector}')")
        await page.click(initial_editor_selector)

        active_body_selector = 'div[role="textbox"][contenteditable="true"]'
        await page.wait_for_selector(active_body_selector, state="visible")
        print("   (Full editor activated)")

        await fill_and_save_note_editor(page, note_data)
        
        print(f"-> Note '{note_data['title']}' created successfully.")
        return True
    except Error as e:
        print(f"❌ Failed to create first note '{note_data['title']}': {e}")
        return False


async def create_subsequent_keep_note(page: Page, note_data: dict):
    """Handles creating all notes after the first one, using the 'c' shortcut."""
    print(f"--- Creating note: '{note_data['title']}' ---")
    try:
        await page.keyboard.press('c')
        
        body_editor_selector = 'div[role="textbox"][contenteditable="true"]'
        await page.wait_for_selector(body_editor_selector, state="visible")
        print("   (New note editor opened)")

        await page.keyboard.press('Backspace')
        print("   (Corrected stray 'c' character from shortcut)")

        await fill_and_save_note_editor(page, note_data)

        print(f"-> Note '{note_data['title']}' created successfully.")
        return True
    except Error as e:
        print(f"❌ Failed to create note '{note_data['title']}': {e}")
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(500)
        return False


async def main():
    """Main function to run the importer script."""
    parser = argparse.ArgumentParser(description="Import notes from a JSON file into Google Keep.")
    parser.add_argument("json_file", type=str, help="Path to the JSON file containing notes.")
    args = parser.parse_args()

    try:
        with open(args.json_file, 'r') as f:
            notes_to_create = json.load(f)
        print(f"Found {len(notes_to_create)} notes to import from '{args.json_file}'.")
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error reading JSON file: {e}")
        return

    async with async_playwright() as p:
        page = None
        try:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            page = context.pages[0]
            print("✅ Successfully connected to the running Chrome instance.")
        except Error:
            print("❌ Failed to connect to browser.")
            print("   Please ensure you have started Chrome with the remote debugging port open.")
            print("   Command: /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222 --user-data-dir=$(pwd)/chrome-debug-profile")
            return

        try:
            print("Navigating to Google Keep...")
            await page.goto("https://keep.google.com")

            initial_note_box_selector = 'div:text-is("Take a note…")'
            print(f"Waiting for UI to be ready with selector: '{initial_note_box_selector}'")
            await page.wait_for_selector(initial_note_box_selector, state="visible", timeout=30000)
            print("✅ Google Keep UI is ready.")

            successful_notes = []
            failed_notes = []

            if notes_to_create:
                print("\nProcessing first note...")
                first_note = notes_to_create[0]
                success = await create_first_keep_note(page, first_note)
                if success:
                    successful_notes.append(first_note['title'])
                else:
                    failed_notes.append(first_note['title'])

            for i, note in enumerate(notes_to_create[1:]):
                print(f"\nProcessing note {i+2}/{len(notes_to_create)}...")
                success = await create_subsequent_keep_note(page, note)
                if success:
                    successful_notes.append(note['title'])
                else:
                    failed_notes.append(note['title'])
            
            print("\n\n--- Import Complete ---")
            print(f"Successfully created: {len(successful_notes)} notes")
            if successful_notes:
                for title in successful_notes:
                    print(f"  - {title}")
            
            print(f"\nFailed to create: {len(failed_notes)} notes")
            if failed_notes:
                for title in failed_notes:
                    print(f"  - {title}")

        except Error as e:
            print("\n" + "="*20 + " AN ERROR OCCURRED " + "="*20)
            print(f"❌ Error during automation: {e}")
            if page:
                screenshot_path = "debug_screenshot.png"
                html_path = "debug_page.html"
                print(f"\n📸 Saving screenshot to '{screenshot_path}' for debugging.")
                await page.screenshot(path=screenshot_path, full_page=True)
                print(f"📄 Saving page HTML to '{html_path}' for debugging.")
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(await page.content())
                print("\n🔍 Please inspect the screenshot and HTML file.")
            print("="*62)
        
        finally:
            print("\nScript finished. The browser remains open.")

if __name__ == "__main__":
    asyncio.run(main())
