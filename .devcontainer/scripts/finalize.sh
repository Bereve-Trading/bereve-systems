cd /workspaces/bereve-systems
sudo chown vscode:vscode -R .

echo -e "\n>> Installing apt dependencies.. \n"
sudo apt update
sudo apt install -y git-lfs net-tools iputils-ping netcat-openbsd

echo -e "\n>> Running: pip install..\n"
sudo pip install --upgrade pip
pip install -r ./src/backend/requirements.txt -r ./src/session_bot/requirements.txt
playwright install --with-deps chromium

echo -e "\n>> Running: npm install..\n"
cd ./src/frontend
npm install -g npm@latest
npm install
npm run build