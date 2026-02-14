cd /workspaces/bereve-systems
sudo chown vscode:vscode -R .

echo -e "\n>> Installing apt dependencies.. \n"
sudo apt update
sudo apt install -y git-lfs net-tools iputils-ping netcat-openbsd

echo -e "\n>> Running: pip install..\n"
sudo pip install --upgrade pip
pip install -r /workspaces/bereve-systems/bots/session_bot/requirements.txt