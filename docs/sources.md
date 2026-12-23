# Source inventory and citation policy

Review date · 22 December 2026. The private development checkout at inspection was `3aa2f21dc1ab65460fe8999b7185be9dfc84199e`. This review describes the working files, including local modifications. HEAD alone cannot reproduce the reviewed configuration. The hashes record the original audit. Its application code was recorded locally at `b083ce8`. Links now follow the renamed Inhabyt files, so changes to branding and configuration can also change a hash.

## Release dependency

The original inspection found `memory.py` and `writer.py` on disk but outside the Git index. Both are now tracked with their callers and installer dependencies. The table preserves the original review state alongside the current filenames. The modules contain application logic. Conversations, writing projects and learned skills belong to the separate local profile.

- Setup imports the memory checker. Persona and automatic retrieval import memory definitions as well. [setup L39–46](../setup#L39-L46) · [persona.py L6–8](../persona.py#L6-L8) · [agent.py L236–238](../agent.py#L236-L238)
- The normal speaker and task tool builder imports the long-request detector before checking whether the request involves writing. The file actions also import Writer on demand. [agent.py L613–616](../agent.py#L613-L616) · [agent.py L684–688](../agent.py#L684-L688) · [actions.py L51–61](../actions.py#L51-L61)

The [Git ignore rules](../.gitignore) allow individual release files by name. Review new paths before adding them. Ignore rules do not protect tracked files, forced additions or personal information copied into public files.

## Reviewed application files

| Working file | Git state at review | SHA-256 |
|---|---|---|
| [actions.py](../actions.py) | Modified | `caf7efa4fed8839a5985b939ed7afff413b56d1a54b92b2af52eba1a14a4ae1a` |
| [agent.py](../agent.py) | Modified | `41f54e70f8250c8827eb757745424c181893ce767b76ef29cc290c394962f510` |
| [app.py](../app.py) | Tracked, unchanged | `05b3af9c9b232c6203316e5ba4a5f2266bca9745d527593042ba7464fb9d72d8` |
| [browser.py](../browser.py) | Tracked, unchanged | `c4131fb7c7fc0f5baedb7b88eed40ab02664fe53a082513ed4e6daf5ee5e5400` |
| [context_window.py](../context_window.py) | Modified | `a235a61fb9a20aba14da54862d01920b83b5822ade1119cc10136edeb9e5f781` |
| [desktop.py](../desktop.py) | Tracked, unchanged | `8cd92cdda6fa7ba3ab88ad3118282573b82fc20176fa3ee09ffac004e2478b9b` |
| [documents.py](../documents.py) | Modified | `09349f57299cdca89c2c5e55ada26ada903d8f0a50706278909a83b62ec2315e` |
| [downloads.py](../downloads.py) | Tracked, unchanged | `95d9e1246aad634991063dfe118671a46ac318dbe7014b226a730921afbbc552` |
| [firefox_player.py](../firefox_player.py) | Tracked, unchanged | `bfaef317c12f144d3770afc30dff84d0eaec4d3609910dd5f8c22720ccfc9fe2` |
| [identity.py](../identity.py) | Tracked, unchanged | `2355a29a113429c211ef27f97ac95bcec7f9a14c82579f22d0c262054278f5ca` |
| [launcher.py](../launcher.py) | Tracked, unchanged | `54b0cc239b5f29b7dbd0b4d38b9640917a568ab80b5fecd4755a6926ee42cfd5` |
| [maintenance.py](../maintenance.py) | Tracked, unchanged | `c2b526e608b12f2b3912357cd07f3e185868424dcd757dcd9eb06da1956b7736` |
| [memory.py](../memory.py) | Untracked | `a0f696ede5c1ec17d0588c59d331fafdb11fe781b74a70594c24ac69391ad370` |
| [persona.py](../persona.py) | Modified | `17916f4f490b815c816b5da73335474f818ae1228566f85b345167b31efaf313` |
| [reader.py](../reader.py) | Modified | `a5e47e2dd45c51b2d6cb4f754d53989e48196922a7cd4d4d940de3e2eaca4b21` |
| [services.py](../services.py) | Tracked, unchanged | `5f3acbb24c2764932b44bff72799e34daf170b1f8784d55fba0c9eaf2e0dc971` |
| [skills.py](../skills.py) | Modified | `35cfdca04d0a8571412441f789f54565972e98b1538baf99c4cdd033c6f86369` |
| [voice.py](../voice.py) | Tracked, unchanged | `78bf57e7acfd8b0fcfa51790158e7d5d89975059a46f4a5e88db228ebdb67c95` |
| [writer.py](../writer.py) | Untracked | `c9a2de5a7fe308f83b6fe8b974ec653ce20613df777d2ef285a8a7e0b0523008` |
| [inhabyt](../inhabyt) | Tracked, unchanged | `5ef35f720533335c55a9ad13f8ce244cc8a962a6d49b56891e5515d53b768e34` |
| [setup](../setup) | Modified | `ae590764f35fba5fbf30430d33888503dce004dbfd925e2f2555c7df766eac5e` |
| [inhabyt.css](../inhabyt.css) | Tracked, unchanged | `347c74b4b9a87accb0004601a225610a52b75c8e1a0e5eccc87acc6f949b9321` |
| [inhabyt.svg](../inhabyt.svg) | Tracked, unchanged | `38150cd67639e41737ac428f941863de157e1185e76e899c8b97a682955f2756` |
| [requirements.txt](../requirements.txt) | Modified | `cc73bc3b15804a3089c20925dfa7583d70ae12beb70b8d997a7a137b159f571c` |

## Reading and maintaining the audit

Relative links point to the source beside this directory and use GitHub line anchors. They follow the checked-out revision. A changed digest means a citation needs rechecking against the named method. The table covers the Python modules, entry scripts, dependencies and UI assets. It excludes the documentation, repository metadata, private state and installed packages.

The findings are based on inspected control flow, persistence and Git inventory. Proposed acceptance checks describe observable product behavior to verify on an installed system. No model benchmark, hardware measurement, account operation or clean installation was conducted for this documentation pass.

[Return to the audit index](README.md)
