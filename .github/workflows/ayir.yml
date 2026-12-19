name: MIRTI FILM DIZI SPOR

on:
  workflow_dispatch:
  schedule:
    - cron: "0 */6 * * *"

permissions:
  contents: write

concurrency:
  group: mirti
  cancel-in-progress: false

jobs:
  guncelle:
    runs-on: ubuntu-latest
    timeout-minutes: 120

    steps:
      - name: Repo al
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Python kur
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Paketleri kur
        run: |
          pip install --upgrade pip
          pip install requests pyyaml

      - name: Git ayar
        run: |
          git config user.name "MIRTI68 Bot"
          git config user.email "mirti68@users.noreply.github.com"

      # ================= MIRTIFILM =================
      - name: mirtifilm calistir
        id: film
        continue-on-error: true
        run: python mirtifilm.py

      - name: mirtifilm biteni yaz
        if: always()
        run: |
          git add -A -- "*.m3u" "*.txt" "*.json" || true
          if git diff --cached --quiet; then
            echo "mirtifilm degisiklik yok"
          else
            git commit -m "mirtifilm guncelle"
            git pull --rebase origin main || git rebase --abort
            git push origin main
          fi

      # ================= MIRTIDIZI =================
      - name: mirtidizi calistir
        id: dizi
        continue-on-error: true
        run: |
          git pull --rebase origin main || true
          python mirtidizi.py

      - name: mirtidizi biteni yaz
        if: always()
        run: |
          git add -A -- "*.m3u" "*.txt" "*.json" || true
          if git diff --cached --quiet; then
            echo "mirtidizi degisiklik yok"
          else
            git commit -m "mirtidizi guncelle"
            git pull --rebase origin main || git rebase --abort
            git push origin main
          fi

      # ================= MIRTISPOR =================
      - name: mirtispor calistir
        id: spor
        continue-on-error: true
        run: |
          git pull --rebase origin main || true
          python mirtispor.py

      - name: mirtispor biteni yaz
        if: always()
        run: |
          git add -A -- "*.m3u" "*.txt" "*.json" || true
          if git diff --cached --quiet; then
            echo "mirtispor degisiklik yok"
          else
            git commit -m "mirtispor guncelle"
            git pull --rebase origin main || git rebase --abort
            git push origin main
          fi

      - name: Sonuc
        if: always()
        run: |
          echo "mirtifilm: ${{ steps.film.outcome }}"
          echo "mirtidizi: ${{ steps.dizi.outcome }}"
          echo "mirtispor: ${{ steps.spor.outcome }}"
