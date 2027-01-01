# Synology Manager

**Uma aplicação de ambiente de trabalho para aceder facilmente a pastas NAS no Linux Mint MATE.**

[English](../README.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · Português · [简体中文](README.zh-CN.md)

**1.0.0-rc2 — pré-lançamento para testes.** Licença: **GPL-3.0-only**.
Projeto comunitário independente, sem afiliação nem aprovação da Synology Inc.

![](/docs/img/pt.png)

## Para que serve?

Um gestor de ficheiros pode abrir uma pasta de rede através de `smb://`. No entanto,
alguns editores de vídeo, bibliotecas multimédia e outras aplicações funcionam melhor
com caminhos normais do sistema de ficheiros. O Synology Manager monta uma partilha
SMB através do CIFS do Linux e disponibiliza um caminho como `/mnt/nas/ARCHIVE`.

Destina-se a computadores cujos NAS são ligados apenas quando necessários. Um NAS
desligado não é um erro: a aplicação aguarda que o serviço SMB fique disponível e pode
ligar a partilha automaticamente. Nem todos os NAS têm de estar online ao iniciar a
sessão. A aplicação não altera `/etc/fstab` nem desliga fisicamente os dispositivos.

## Funcionalidades e funcionamento

- Procurar servidores SMB ou adicionar um NAS pelo nome do servidor ou endereço IP.
- Listar pastas partilhadas, testar o acesso e guardar palavras-passe no GNOME Keyring.
- Ligar automaticamente e mostrar estado, capacidade, espaço utilizado/livre e percentagem.
- Apresentar primeiro os NAS disponíveis, por ordem alfabética dentro de cada grupo.
- Gerir marcadores do Caja para partilhas montadas e disponíveis, preservando outros marcadores.
- Desligar normalmente as partilhas e bloquear temporariamente a ligação automática.
- Funcionar na área de notificação, iniciar com a sessão e abrir o DSM no navegador.
- Disponibilizar sete idiomas de interface, incluindo português europeu.

A interface funciona como utilizador normal. Um helper separado, pertencente a root
e autorizado pelo Polkit, valida os pedidos de montagem/desmontagem em `/mnt/nas`.
As palavras-passe não são passadas em argumentos de comandos nem guardadas no JSON
dos dispositivos. As montagens usam `nosuid,nodev,noexec`.

Ao desligar, guarda-se primeiro um bloqueio da montagem automática. Uma partilha
ocupada **não é desmontada à força**. O bloqueio mantém-se após reiniciar a aplicação
e termina após um ciclo offline/online detetado ou uma ligação manual bem-sucedida.
Uma falha de rede pode parecer esse ciclo; não é uma ferramenta de gestão de energia.

## Instalação

Plataforma de destino: **Linux Mint 22.1 MATE / base Ubuntu 24.04**. São necessários
Python 3, GTK 3, PyGObject, Caja, Polkit, CIFS/Samba, Avahi, Ayatana AppIndicator e um
Secret Service funcional, como GNOME Keyring. Instale o DEB com apt para resolver as
dependências. Outros ambientes ainda não foram validados. SMB1 não é suportado.

Transfira `synology-manager_1.0.0~rc2_all.deb` da secção **Releases** deste repositório.
Na pasta da transferência, com a sua conta normal de ambiente de trabalho:

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

**Termine a sessão do ambiente de trabalho e volte a entrar.** Abrir outro terminal
não é suficiente. Depois inicie o Synology Manager no menu de aplicações ou execute
`synology-manager`. Adicione apenas utilizadores de confiança ao grupo: este permite
pedir montagens e desmontagens NAS. **Nunca execute a interface com sudo.**

Ao migrar uma instalação manual anterior, feche a aplicação antiga e execute
`synology-manager-setup` sem sudo. A ferramenta cria cópias dos lançadores pessoais,
atualiza-os para o pacote e mantém a opção de arranque automático.
A pasta de código-fonte anterior não é eliminada.

## Primeiros passos

1. Clique em **Adicionar**, procure o NAS ou introduza o endereço e a conta SMB.
2. Obtenha as pastas partilhadas, selecione uma e teste a ligação. Guarde a palavra-passe
   no chaveiro para ligações automáticas. A lista de dispositivos começa vazia.
3. Faça duplo clique para abrir a partilha no Caja. O menu do botão direito inclui
   definições, montagem automática/palavra-passe, remoção, cópia do caminho e **Abrir DSM**.
4. Antes de desligar um NAS, termine transferências e feche os programas que o utilizam.
   Escolha **Desligar** e aguarde **Pronto para desligar**. Verifique também outros
   computadores que usem o NAS e desligue-o fisicamente por sua iniciativa.

Um NAS disponível mas desmontado fica no grupo superior. Os tamanhos são apresentados
em GiB/TiB. O DSM abre `http://<servidor-NAS>:5000/`; o navegador trata dos redirecionamentos.
Ainda não é possível configurar portas DSM personalizadas. A palavra-passe SMB não
é enviada para o navegador.

Fechar a janela apenas a oculta; **Sair** na área de notificação termina a aplicação.
Nesse menu pode ativar o arranque com a sessão. **🌐 Language** tem sempre o mesmo nome,
e os idiomas aparecem na sua própria língua. Após escolher, saia e volte a iniciar.
No primeiro arranque usa-se o idioma do sistema, se suportado, ou inglês.
Os registos antigos e os diagnósticos externos mantêm o idioma original.

## Atualizar e remover

Feche a aplicação antes de instalar um novo DEB com apt. As definições e palavras-passe
são preservadas. Antes de remover, desligue normalmente as partilhas se necessário,
desative o arranque automático e feche a aplicação:

```bash
sudo apt remove synology-manager
```

Definições: `~/.config/synology-manager/`; registos: `~/.local/state/synology-manager/`;
palavras-passe: GNOME Keyring. Mesmo purge não elimina dados pessoais nem ficheiros
NAS e não força desmontagens. A pertença ao grupo mantém-se; para a revogar:

```bash
sudo gpasswd -d "$USER" synology-manager
```

## Limitações e participação

Este pré-lançamento ainda precisa de testes reais do MATE, do ciclo de vida do pacote,
de falhas de rede e de utilização prolongada. Operações CIFS no kernel podem continuar
bloqueadas apesar do tempo limite; sair da interface não as cancela. Os controlos de
versão dos marcadores reduzem conflitos com o Caja, mas não oferecem uma transação
partilhada. O aviso `Gdk-CRITICAL` continua em investigação. Um ficheiro de bloqueios
danificado impede o arranque da monitorização.

Nos relatórios, inclua versão, sistema e passos de reprodução. Remova palavras-passe,
nomes de utilizador, endereços privados e caminhos pessoais dos registos publicados.
Documentação técnica em inglês: [segurança](SECURITY.md), [construção](BUILDING.md),
[notas de versão](RELEASE_NOTES.md), [testes](TEST_STATUS.md).
Texto completo da licença: [LICENSE](../LICENSE).

## Contacto

GitHub: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
