import os
import time
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium_stealth import stealth
from fake_useragent import UserAgent
from selenium.common.exceptions import NoSuchElementException

# --- Paraphrase locale ---
from transformers import pipeline

# Charger le modèle de paraphrase français
print("[🧠] Chargement du modèle de paraphrase local...")
paraphraseur = pipeline("text2text-generation", model="cmarkea/bart-base-paraphrase-fr")
print("[✔] Modèle prêt !")

# Configuration Selenium
CHROME_DRIVER_PATH = "./chromedriver.exe"
BASE_URL = "https://www.amazon.fr/s?k=parfum+gentleman+givenchy+homme"

# Dossiers
os.makedirs("produits", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

# User-Agent aléatoire
ua = UserAgent()
user_agent = ua.random

# Options Chrome
options = Options()
options.add_argument(f"user-agent={user_agent}")
options.add_argument("--start-maximized")

# Démarrage Chrome
driver = webdriver.Chrome(service=ChromeService(CHROME_DRIVER_PATH), options=options)

# Stealth patch
stealth(driver,
    languages=["fr-FR", "fr"],
    vendor="Google Inc.",
    platform="Win32",
    webgl_vendor="Intel Inc.",
    renderer="Intel Iris OpenGL Engine",
    fix_hairline=True,
)

# Accès à Amazon
driver.get(BASE_URL)
time.sleep(5)

# --- Fonction pour paraphraser localement ---
def paraphraser_texte_local(texte_original):
    if not texte_original or texte_original.strip() == "":
        return "Description non disponible."
    try:
        result = paraphraseur(f"paraphraser: {texte_original}", max_length=512, num_return_sequences=1, temperature=0.7)
        texte_paraphrase = result[0]["generated_text"].strip()
        return texte_paraphrase
    except Exception as e:
        print(f"[!] Erreur paraphrase : {e}")
        return texte_original

# --- Boucle sur les produits ---
index = 5
produit_index = 1

while True:
    xpath = f"/html/body/div[1]/div[1]/span[1]/div/div[{index}]/div/div/span/div/div[1]/div/div/div/span[1]/a/div/span/span/h2/span"
    try:
        titre_elem = driver.find_element(By.XPATH, xpath)
        nom = titre_elem.text.strip()
        lien = titre_elem.find_element(By.XPATH, "./ancestor::a").get_attribute("href")

        # Ouvrir l'onglet produit
        driver.execute_script("window.open(arguments[0]);", lien)
        driver.switch_to.window(driver.window_handles[1])
        time.sleep(random.uniform(2.5, 4))

        try:
            description = driver.find_element(By.ID, "productDescription").text.strip()
        except NoSuchElementException:
            try:
                description = driver.find_element(By.ID, "feature-bullets").text.strip()
            except NoSuchElementException:
                description = "Description non disponible."

        # --- Paraphrase locale ---
        description_paraphrasee = paraphraser_texte_local(description)

        # Nom de fichier
        nom_fichier = "".join(c for c in nom if c.isalnum() or c in (' ', '_')).rstrip().replace(" ", "_")

        # Sauvegarde dans fichier
        with open(f"produits/{nom_fichier}.txt", "w", encoding="utf-8") as f:
            f.write(f"Nom : {nom}\nLien : {lien}\n\nDescription (paraphrasée) :\n{description_paraphrasee}")

        # Capture écran
        driver.save_screenshot(f"screenshots/{nom_fichier}.png")
        print(f"[✔] Produit {produit_index} sauvegardé : {nom}")

        produit_index += 1
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
        time.sleep(random.uniform(1.5, 2.5))

    except Exception as e:
        print(f"[!] Fin de la liste ou erreur à l'index {index} : {e}")
        break

    index += 1

# Fermer le navigateur
driver.quit()
