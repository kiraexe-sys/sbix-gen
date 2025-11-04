import subprocess
import sys
import requests
import json
import webbrowser
import os
from colorama import init, Fore, Style
from datetime import datetime

# Auto-install helpful packages if missing
required_packages = ["requests", "colorama"]
# Optional TTS package
optional_packages = ["pyttsx3"]
for package in required_packages + optional_packages:
    try:
        __import__(package)
    except ImportError:
        try:
            print(f"📦 Installing missing package: {package}")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        except Exception as e:
            print(f"{Fore.RED}Could not install {package}: {e}")

# Now import optional ones safely
try:
    import pyttsx3
except Exception:
    pyttsx3 = None

init(autoreset=True)

API_KEY = "AIzaSyC8QaRUTaQWYUNRi4y7eRSOxRQfxQ7oNZ8"
MODEL_NAME = "models/gemini-2.5-flash"

# ------------------- Helpers -------------------
def get_downloads_folder():
    # Cross-platform best-effort Downloads folder
    if sys.platform.startswith("win"):
        downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads")
    elif sys.platform.startswith("darwin"):
        downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads")
    else:
        # Android common path for many environments; fallback to home/Downloads
        default = os.path.join(os.path.expanduser("~"), "Downloads")
        alt = "/storage/emulated/0/Download"
        downloads_folder = alt if os.path.exists(alt) else default
    os.makedirs(downloads_folder, exist_ok=True)
    return downloads_folder

def safe_filename(base, ext="html"):
    safe_base = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in base)[:200]
    i = 1
    downloads = get_downloads_folder()
    while True:
        name = f"{safe_base}_{i}.{ext}"
        path = os.path.join(downloads, name)
        if not os.path.exists(path):
            return path
        i += 1

def ai_request_text(prompt, timeout=60):
    """
    Generic call to the Generative Language API to get text output.
    Returns the text (string) or None on failure.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/{MODEL_NAME}:generateContent?key={API_KEY}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    headers = {"Content-Type": "application/json"}
    try:
        resp = requests.post(url, headers=headers, data=json.dumps(payload), timeout=timeout)
    except Exception as e:
        print(Fore.RED + "❌ Request failed:", e)
        return None
    if resp.status_code != 200:
        print(Fore.RED + "❌ Error response:", resp.status_code, resp.text)
        return None
    try:
        data = resp.json()
        text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        if not text:
            print(Fore.RED + "❌ Empty response from AI.")
            return None
        return text
    except Exception as e:
        print(Fore.RED + "❌ Error parsing response:", e)
        return None

# ------------------- UI / Banner -------------------
def print_banner():
    banner = r"""
 ____  ____  _____  __      ____  _____ _   _ 
/ ___|| __ )_ _\ \/ /     / ___|| ____| \ | |
\___ \|  _ \| | \  /_____| |  _|  _| |  \| |
 ___) | |_) | | /  \_____| |_| | |___| |\  |
|____/|____/___/_/\_\     \____|_____|_| \_|
"""
    print(Fore.CYAN + banner)
    print(Fore.YELLOW + "Welcome to sbix_gen - Interactive Website Generator!\n")

# ------------------- Template selection -------------------
def select_template():
    print(Fore.GREEN + "اختر نوع الموقع / الخدمة:")
    print(Fore.MAGENTA + "1 - Agency Site")
    print(Fore.MAGENTA + "2 - Normal Site")
    print(Fore.MAGENTA + "3 - Product/Store Site")
    print(Fore.MAGENTA + "4 - Generate by Custom Prompt (by prompt)")
    print(Fore.MAGENTA + "5 - Chat with sbix-ai (الدردشة)")
    print(Fore.MAGENTA + "6 - Tools (مجموع الأدوات)")
    while True:
        choice = input(Fore.CYAN + "أدخل رقم الخيار: ").strip()
        if choice in ["1","2","3","4","5","6"]:
            return choice
        print(Fore.RED + "خيار غير صالح، حاول مرة أخرى.")

# ------------------- Ask details -------------------
def ask_details(choice):
    data = {}
    if choice == "1":  # Agency
        data['name'] = input("📝 Enter your agency name: ").strip() or "My Agency"
        data['slogan'] = input("📝 Enter your agency slogan: ").strip() or "Great ideas"
        data['idea'] = input("📝 Describe briefly what your agency does: ").strip() or "We build digital products."
    elif choice == "2":  # Normal site
        data['name'] = input("📝 Enter your website name: ").strip() or "My Website"
    elif choice == "3":  # Product/Store
        data['name'] = input("📝 Enter your store name: ").strip() or "My Store"
        products = input("📝 Enter product names (comma separated): ").strip()
        data['products'] = [p.strip() for p in products.split(",") if p.strip()] or ["Product A","Product B"]
    elif choice == "4":  # Custom Prompt
        data['prompt'] = input("🧠 Enter your full prompt for the website:\n> ").strip() or "Modern Moroccan AI website"
    return data

# ------------------- Webpage generator (existing) -------------------
def generate_webpage(prompt):
    full_prompt = f"""Generate a complete, modern, responsive HTML page (single file) with embedded CSS and JavaScript about:
"{prompt}".
Requirements:
- Include semantic header and footer. Footer must contain the exact text: "Generated by @ankot_rida".
- Include product/service cards if relevant, clear call-to-action buttons, accessible forms (if applicable), and a visible mobile menu.
- Add modern UI animations, subtle background animation, and smooth transitions. Keep animations performant and accessible (prefers-reduced-motion respected).
- Make layout fully responsive (mobile/tablet/desktop). Use clean, maintainable CSS (comments allowed).
- Include basic SEO meta tags (title, description, viewport) and proper alt text for images (use placeholders).
- Use placeholder images and sample content where needed.
- Output rules: Return ONLY the complete HTML code (no explanations, no extra text, no markdown). The file should be ready to save as index.html.
"""
    print(Fore.MAGENTA + "\n=== Prompt sent to AI (webpage) ===")
    print(full_prompt[:800] + ("..." if len(full_prompt) > 800 else ""))
    print(Fore.MAGENTA + "========================\n")
    return ai_request_text(full_prompt)

# ------------------- Post-generation menu -------------------
def post_generation_menu(filepath):
    abs_path = os.path.abspath(filepath)
    print(Fore.YELLOW + f"\nFile saved at: {abs_path}")
    while True:
        print(Fore.MAGENTA + "\nشنو بغيتي دابا؟")
        print(Fore.CYAN + "1 - Open file in browser and return to menu (افتح و عد للميـنو)")
        print(Fore.CYAN + "2 - Return to menu without opening (عد للميـنو)")
        print(Fore.CYAN + "3 - Exit program (خرج)")
        choice = input(Fore.GREEN + "أدخل رقم الخيار: ").strip()
        if choice == "1":
            try:
                webbrowser.open("file://" + abs_path)
                print(Fore.CYAN + "🌐 Opening in browser...")
            except Exception as e:
                print(Fore.RED + "❌ Failed to open browser:", e)
            return False
        elif choice == "2":
            return False
        elif choice == "3":
            return True
        else:
            print(Fore.RED + "خيار غير صالح، حاول مرة أخرى.")

# ------------------- Chat with sbix-ai -------------------
def chat_with_sbix_ai():
    print(Fore.CYAN + "\n--- Chat with sbix-ai ---")
    print(Fore.YELLOW + "Type 'exit' to leave chat, 'save' to save transcript, 'help' for options.")
    convo = []
    while True:
        user_msg = input(Fore.GREEN + "You: ").strip()
        if not user_msg:
            continue
        if user_msg.lower() in ("exit","quit"):
            print(Fore.CYAN + "Exiting chat.")
            break
        if user_msg.lower() == "help":
            print(Fore.MAGENTA + "Commands: 'save' to save chat, 'exit' to quit.")
            continue
        if user_msg.lower() == "save":
            save_chat_transcript(convo)
            continue

        # Add to convo and build a summarised prompt with history (lightweight)
        convo.append({"role": "user", "text": user_msg})
        # Build a prompt that keeps last N exchanges for context
        history_text = ""
        for turn in convo[-10:]:
            role = "User" if turn["role"] == "user" else "AI"
            history_text += f"{role}: {turn['text']}\n"
        prompt = f"You are sbix-ai, a helpful Moroccan-friendly assistant. Continue the conversation.\n\n{history_text}\nAI:"
        ai_reply = ai_request_text(prompt)
        if not ai_reply:
            print(Fore.RED + "No reply from AI.")
            continue
        # Trim reply and append
        ai_reply_clean = ai_reply.strip()
        convo.append({"role": "ai", "text": ai_reply_clean})
        print(Fore.MAGENTA + "sbix-ai: " + Fore.WHITE + ai_reply_clean)

    # When exit, offer save
    if convo:
        should_save = input(Fore.CYAN + "Save this chat transcript? (y/N): ").strip().lower()
        if should_save == "y":
            save_chat_transcript(convo)

def save_chat_transcript(convo):
    if not convo:
        print(Fore.RED + "No conversation to save.")
        return
    downloads = get_downloads_folder()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(downloads, f"sbix_ai_chat_{timestamp}.txt")
    try:
        with open(filename, "w", encoding="utf-8") as f:
            for turn in convo:
                role = "You" if turn["role"] == "user" else "sbix-ai"
                f.write(f"{role}: {turn['text']}\n\n")
        print(Fore.GREEN + f"Chat saved to: {filename}")
    except Exception as e:
        print(Fore.RED + "Failed to save chat:", e)

# ------------------- Tools Menu -------------------
def tools_menu():
    while True:
        print(Fore.CYAN + "\n--- Tools Menu (sbix-tools) ---")
        print(Fore.MAGENTA + "1 - Generate SEO meta tags for a site")
        print(Fore.MAGENTA + "2 - Generate sample products JSON")
        print(Fore.MAGENTA + "3 - Generate a simple SVG logo (save .svg)")
        print(Fore.MAGENTA + "4 - Text-to-Speech (read text aloud locally)")
        print(Fore.MAGENTA + "5 - Back to main menu")
        choice = input(Fore.GREEN + "أدخل رقم الخيار: ").strip()
        if choice == "1":
            site_name = input("Site name: ").strip() or "My Website"
            desc = input("Short description (optional): ").strip() or f"{site_name} - Modern website"
            generate_seo_meta(site_name, desc)
        elif choice == "2":
            store_name = input("Store name: ").strip() or "My Store"
            products = input("Enter products (comma separated) or leave empty for sample: ").strip()
            products_list = [p.strip() for p in products.split(",") if p.strip()] if products else []
            generate_products_json(store_name, products_list)
        elif choice == "3":
            name = input("Logo text (short): ").strip() or "SBIX"
            generate_svg_logo(name)
        elif choice == "4":
            do_text_to_speech()
        elif choice == "5":
            return
        else:
            print(Fore.RED + "خيار غير صالح، حاول مرة أخرى.")

def generate_seo_meta(site_name, description):
    prompt = f"Generate SEO meta tags (title, meta description, open graph tags) for a website named '{site_name}'. Description: '{description}'. Return only the HTML meta tags block."
    result = ai_request_text(prompt)
    if not result:
        print(Fore.RED + "Failed to generate SEO meta tags.")
        return
    downloads = get_downloads_folder()
    filename = safe_filename(f"{site_name}_seo", ext="html")
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(result)
        print(Fore.GREEN + f"SEO meta tags saved to: {filename}")
    except Exception as e:
        print(Fore.RED + "Failed to save SEO file:", e)

def generate_products_json(store_name, products_list):
    if not products_list:
        # Ask AI to create sample products
        prompt = f"Create 6 sample product entries (name, id, price, stock, description, image placeholder) for a store named '{store_name}'. Return JSON array only."
        result = ai_request_text(prompt)
        if not result:
            print(Fore.RED + "Failed to generate products JSON.")
            return
        # Try to parse JSON from AI (some models return text; try to find JSON)
        try:
            # find first '{' or '['
            start = result.find('[')
            json_text = result[start:] if start != -1 else result
            products = json.loads(json_text)
        except Exception:
            # fallback: wrap as a single sample product
            products = [{"id":"prod_1","name":"Sample Product","price":9.99,"stock":10,"description":"Sample","image":"placeholder.jpg"}]
    else:
        products = []
        for i, p in enumerate(products_list, start=1):
            products.append({
                "id": f"prod_{i}",
                "name": p,
                "price": 9.99,
                "stock": 10,
                "description": f"Description for {p}",
                "image": "placeholder.jpg"
            })
    downloads = get_downloads_folder()
    filename = safe_filename(f"{store_name}_products", ext="json")
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(products, f, indent=2, ensure_ascii=False)
        print(Fore.GREEN + f"Products JSON saved to: {filename}")
    except Exception as e:
        print(Fore.RED + "Failed to save products JSON:", e)

def generate_svg_logo(text):
    prompt = f"Generate a simple, modern SVG logo containing the text '{text}'. Keep output as raw SVG code only, no surrounding explanation. Use clean shapes and minimal style."
    result = ai_request_text(prompt)
    if not result:
        print(Fore.RED + "Failed to generate SVG.")
        return
    # Try to extract <svg ...>...</svg>
    start = result.find("<svg")
    end = result.rfind("</svg>")
    svg_code = result[start:end+6] if start != -1 and end != -1 else result
    downloads = get_downloads_folder()
    filename = safe_filename(f"{text}_logo", ext="svg")
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(svg_code)
        print(Fore.GREEN + f"SVG logo saved to: {filename}")
    except Exception as e:
        print(Fore.RED + "Failed to save SVG file:", e)

def do_text_to_speech():
    if not pyttsx3:
        print(Fore.RED + "pyttsx3 not available. Install it to enable local TTS.")
        return
    engine = pyttsx3.init()
    print(Fore.CYAN + "Enter text to read aloud (blank line to finish):")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    text = "\n".join(lines).strip()
    if not text:
        print(Fore.RED + "No text provided.")
        return
    try:
        engine.say(text)
        engine.runAndWait()
        print(Fore.GREEN + "Played text with local TTS (pyttsx3).")
    except Exception as e:
        print(Fore.RED + "TTS failed:", e)

# ------------------- Main Loop -------------------
def main():
    print_banner()
    while True:
        choice = select_template()
        if choice in ["1","2","3","4"]:
            details = ask_details(choice)
            if choice == "1":  # Agency
                prompt = (f"Agency website for '{details['name']}' with slogan '{details['slogan']}'. "
                          f"Agency description: '{details['idea']}'. Make it modern with animated background, "
                          "smooth transitions, service cards, and interactive buttons.")
            elif choice == "2":  # Normal
                prompt = f"Normal website for '{details['name']}' with modern responsive design."
            elif choice == "3":  # Product
                prod_list = ", ".join(details['products'])
                prompt = (f"Product/Store website for '{details['name']}' with products: {prod_list}. "
                          "Include product cards, add-to-cart buttons, modern background animation, and smooth transitions.")
            else:  # Custom Prompt
                prompt = details['prompt']

            print(Fore.BLUE + "\n⏳ Generating HTML page via AI...\n")
            html_content = generate_webpage(prompt)

            if html_content:
                base_name = (details.get('name') or 'custom_prompt').lower().replace(" ", "_")
                filepath = safe_filename(base_name, ext="html")
                try:
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(html_content)
                    should_exit = post_generation_menu(filepath)
                    if should_exit:
                        print(Fore.CYAN + "👋 Goodbye!")
                        break
                    else:
                        continue
                except Exception as e:
                    print(Fore.RED + "❌ Failed to save file:", e)
            else:
                print(Fore.RED + "❌ Failed to generate page.")
        elif choice == "5":
            chat_with_sbix_ai()
        elif choice == "6":
            tools_menu()
        # After any operation, ask to continue or exit
        while True:
            cont = input(Fore.MAGENTA + "\nBack to main menu? (Y/n): ").strip().lower()
            if cont in ("", "y", "yes"):
                break
            if cont in ("n", "no"):
                print(Fore.CYAN + "👋 Goodbye!")
                return
            print(Fore.RED + "Please type y or n.")

if __name__ == "__main__":
    main()
