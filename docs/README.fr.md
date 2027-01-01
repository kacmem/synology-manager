# Synology Manager

**Une application de bureau pour accéder facilement aux dossiers partagés d’un NAS sous Linux Mint MATE.**

[English](../README.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · Français · [Español](README.es.md) · [Português](README.pt.md) · [简体中文](README.zh-CN.md)

**1.0.0-rc2 — préversion destinée aux essais.** Licence : **GPL-3.0-only**.
Projet communautaire indépendant, non affilié à Synology Inc. et non approuvé par cette société.

![](/docs/img/fr.png)

## À quoi sert l’application ?

Un gestionnaire de fichiers peut ouvrir un dossier réseau avec une adresse `smb://`.
Cependant, certains logiciels de montage vidéo, bibliothèques multimédias et autres
applications fonctionnent mieux avec un chemin de système de fichiers classique.
Synology Manager monte un partage SMB avec le système CIFS de Linux et fournit un
chemin comme `/mnt/nas/ARCHIVE`.

L’application convient aux ordinateurs dont les NAS ne sont allumés qu’en cas de besoin.
Un NAS éteint n’est pas une erreur : le gestionnaire attend que son service SMB soit
disponible et peut le connecter automatiquement. Tous les appareils n’ont pas besoin
d’être en ligne à l’ouverture de session. L’application ne modifie pas `/etc/fstab`
et n’éteint pas physiquement le NAS.

## Fonctions et fonctionnement

- Rechercher des serveurs SMB ou ajouter un NAS par son nom d’hôte ou son adresse IP.
- Lister les partages, tester l’accès et enregistrer les mots de passe dans GNOME Keyring.
- Connecter automatiquement les partages et afficher l’état, la capacité et l’espace utilisé/libre.
- Afficher d’abord les NAS disponibles, par ordre alphabétique dans chaque groupe.
- Gérer les signets Caja des partages montés et disponibles sans supprimer les autres signets.
- Déconnecter normalement les partages et bloquer temporairement leur reconnexion automatique.
- Utiliser la zone de notification, le démarrage à la connexion et DSM dans le navigateur.
- Proposer sept langues d’interface.

L’interface s’exécute avec les droits d’un utilisateur normal. Un programme auxiliaire
séparé, appartenant à root et autorisé par Polkit, vérifie les demandes de montage et
démontage sous `/mnt/nas`. Les mots de passe ne figurent ni dans les arguments de
commande ni dans le JSON des appareils. Les montages utilisent `nosuid,nodev,noexec`.

La déconnexion enregistre d’abord un blocage du montage automatique. Un partage occupé
n’est **pas démonté de force**. Le blocage survit au redémarrage de l’application et
se lève après un cycle hors ligne/en ligne détecté ou une connexion manuelle réussie.
Une coupure réseau peut être interprétée comme ce cycle ; ce n’est pas un outil de gestion d’alimentation.

## Installation

Plateforme cible : **Linux Mint 22.1 MATE / base Ubuntu 24.04**. Dépendances : Python 3,
GTK 3, PyGObject, Caja, Polkit, CIFS/Samba, Avahi, Ayatana AppIndicator et un Secret Service
fonctionnel, par exemple GNOME Keyring. Installez le DEB avec apt pour résoudre les
dépendances. Les autres environnements ne sont pas encore validés. SMB1 n’est pas pris en charge.

Téléchargez `synology-manager_1.0.0~rc2_all.deb` depuis la section **Releases** de ce dépôt.
Dans le dossier de téléchargement, avec votre compte de bureau habituel :

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

**Fermez votre session de bureau puis reconnectez-vous.** Un nouveau terminal ne suffit pas.
Lancez ensuite Synology Manager dans le menu des applications ou avec `synology-manager`.
N’ajoutez au groupe que des utilisateurs de confiance : il autorise les opérations de
montage/démontage NAS. Ne lancez **jamais l’interface avec sudo**.

Pour migrer une ancienne installation manuelle, quittez l’ancienne application puis
exécutez `synology-manager-setup` sans sudo. Les lanceurs personnels sont sauvegardés
puis dirigés vers le paquet ; le choix du démarrage automatique est conservé.
L’ancien dossier de sources n’est pas supprimé.

## Premiers pas

1. Cliquez sur **Ajouter**, recherchez le NAS ou saisissez son adresse et le compte SMB.
2. Récupérez les dossiers partagés, choisissez-en un et testez la connexion. Enregistrez
   le mot de passe dans le trousseau pour la connexion automatique. La liste initiale est vide.
3. Un double-clic ouvre le partage dans Caja. Le clic droit donne accès aux paramètres,
   au montage automatique, au mot de passe, à la suppression de l’entrée et à **Ouvrir DSM**.
4. Avant d’éteindre un NAS, terminez les transferts et fermez les programmes qui l’utilisent.
   Cliquez sur **Déconnecter** et attendez **Prêt à être éteint**. Vérifiez aussi les autres
   ordinateurs utilisant le NAS, puis éteignez-le vous-même.

Un NAS disponible mais démonté reste dans le groupe du haut. Les volumes sont affichés
en GiB/TiB. DSM ouvre `http://<hôte-NAS>:5000/` ; le navigateur gère les redirections.
Les ports DSM personnalisés ne sont pas encore configurables. Le mot de passe SMB n’est pas transmis au navigateur.

Fermer la fenêtre la masque ; **Quitter** dans la zone de notification termine l’application.
Le démarrage automatique se règle dans ce même menu. **🌐 Language** reste identique
dans toutes les langues, dont les noms sont affichés dans leur propre écriture.
Après le choix, quittez et relancez l’application. Au premier lancement, la langue
système est utilisée si elle est prise en charge, sinon l’anglais. Les anciens journaux
et les diagnostics externes ne sont pas retraduits.

## Mise à jour et suppression

Quittez l’application avant d’installer un nouveau DEB avec apt. Les paramètres et
mots de passe sont conservés. Avant la suppression, déconnectez normalement les partages
si nécessaire, désactivez le démarrage automatique et quittez :

```bash
sudo apt remove synology-manager
```

Paramètres : `~/.config/synology-manager/` ; journaux : `~/.local/state/synology-manager/` ;
mots de passe : GNOME Keyring. Même purge ne supprime pas ces données personnelles ni
les fichiers du NAS et ne force pas le démontage. L’appartenance au groupe est conservée ;
pour la retirer séparément :

```bash
sudo gpasswd -d "$USER" synology-manager
```

## Limites et contribution

Cette préversion nécessite encore des essais réels de l’interface MATE, du cycle de vie
du paquet, des coupures réseau et de l’utilisation prolongée. Des opérations CIFS dans
le noyau peuvent rester bloquées malgré un délai d’expiration ; quitter l’interface ne
les annule pas. Les contrôles de version des signets réduisent les conflits avec Caja
sans constituer une transaction commune. L’avertissement `Gdk-CRITICAL` reste à l’étude.
Un fichier de blocage endommagé empêche le démarrage de la surveillance.

Pour signaler un problème, indiquez la version, le système et les étapes de reproduction.
Retirez mots de passe, noms d’utilisateur, adresses privées et chemins personnels des
journaux publiés. Documents techniques en anglais : [sécurité](SECURITY.md),
[compilation du paquet](BUILDING.md), [notes de version](RELEASE_NOTES.md),
[essais](TEST_STATUS.md). Licence complète : [LICENSE](../LICENSE).

## Contact

GitHub: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
