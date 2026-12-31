# Zweiter Nutzer „fern“ auf einem per ssh angebundenen Rechner (hc machine), mit einer Kopie dieses Stands.
# Nur in der Wegwerf-Umgebung, per `source` aus lupe.sh und fuer-dich.sh: setzt repo, heim und rechner.
sudo sed -i '/^XDG_/d' /etc/environment # zeigt sonst auch für den zweiten Nutzer auf Ordner des ersten
sudo useradd -m -s /bin/bash fern
heim=/home/fern
sudo cp -r "$repo" "$heim/repo"
repo=$heim/repo
sudo chown -R fern "$repo"
mkdir -p ~/.ssh
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
sudo install -d -m 700 -o fern "$heim/.ssh"
sudo install -m 600 -o fern ~/.ssh/id_ed25519.pub "$heim/.ssh/authorized_keys"
sudo chmod 755 "$heim"
sudo systemctl start ssh
ssh-keyscan localhost > ~/.ssh/known_hosts 2> /dev/null
hc machine add fern@localhost --name fern --install
rechner=(--machine fern)
