from server import server

if __name__ == "__main__":
    print("Uruchamianie serwera symulacji...")
    print("Adres: http://127.0.0.1:8521")
    print("Zmiana suwaków przebudowuje symulację automatycznie.")
    server.launch()
