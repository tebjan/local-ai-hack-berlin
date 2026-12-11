@{
    LemonadePort = 19305
    GaiaPort = 19420
    Context = 32768
    Slots = 1
    Model = 'Qwen3-0.6B-GGUF'
    ModelRepository = 'unsloth/Qwen3-0.6B-GGUF'
    ModelRevision = '50968a4468ef4233ed78cd7c3de230dd1d61a56b'
    ModelFile = 'Qwen3-0.6B-Q4_0.gguf'
    ModelSha256 = '33bcc57074ec7b6eada5a90651ee546ec0c2b271002c22baf9f1b2dd1e8f75cb'
    Backend = 'cpu'
    Packages = @{
        Lemonade = @{
            Repository = 'lemonade-sdk/lemonade'
            Tag = 'v2026.50.10'
            Name = 'lemonade-embeddable-2026.50.10-windows-x64.zip'
            Sha256 = '873fe1fe9cb31bb5c8420223c265a64b77ca805441aa9fb451f93b1295682ba2'
        }
        LemonadeUi = @{
            Repository = 'lemonade-sdk/lemonade'
            Tag = 'v2026.50.10'
            Name = 'lemonade.msi'
            Sha256 = 'c87504de80beec45337ac98c0fda5620f91ab487a97fb625d4c10771449b94b5'
        }
        Gaia = @{
            Repository = 'amd/gaia'
            Tag = 'v0.28.0'
            Name = 'gaia-core-win32-x64.tar.gz'
            Sha256 = 'b4e2d261f5609d63386ceebd158d8c718f053134f2a118a775f988ccf7aa3152'
        }
        GaiaUi = @{
            Repository = 'amd/gaia'
            Tag = 'v0.28.0'
            Name = 'gaia-agent-ui-0.28.0-x64-setup.exe'
            Sha256 = 'dd5ae492177d49255e9f99b4c04c4a503d14db14c41abe8e2e1c4b59dc3a9c53'
        }
    }
}
