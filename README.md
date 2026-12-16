<p align="center"><img src="site/img/logo.png" width="560" alt="Burrowbay"></p>

Your Nana left you Lot Nine, a fenced patch of beach in the seaside town of Burrowbay, and her old dig-gun, Old Bess. Something under the island is humming. Dig 1,000 metres straight down to find out what.

**[Play it in your browser](https://nearbycoder.github.io/burrowbay/#play)** · **[Download it for Windows, Mac, Linux or Android](https://github.com/nearbycoder/burrowbay/releases/latest)** · **[See the website](https://nearbycoder.github.io/burrowbay/)**

It's free and open source. If you enjoy it, you can [buy me a coffee](https://buymeacoffee.com/nearbycoder).

It's a game about digging a hole, inspired by other games about digging holes. Its town, story, characters, art, text, voices, music and sound are all its own, and it has no connection to the makers of any other game.

## What's in it

- **Ten strata** between the beach and the bottom: Sugar Sand, Driftclay, Smuggler's Loam, Fossil Reef, Basalt Vents, Glowmoss Caverns, Sunken Fleet, Crystal Hollow, Old Machine and the Heartstone. Four sealed gates stand in the way, each opened with a sigil made of three shards that your radar helps you find.
- **Four ways to earn**: sell ore to Marge (watch for her Hot Picks), take bounties from Captain Pike, donate 60 relics in 12 sets to Professor Finch's museum, which earns ticket money while you dig, and smelt ore and craft commissions at Juni's forge. Buried chests and gull banks pay too.
- **Lots to upgrade**: a ten-level Motor that makes Old Bess dig faster, six dig-gun heads that each grow through five sizes, with a trick for every one you buy, eight more gear lines that learn a new ability at levels 5 and 10, ten gadgets, charms, three knack trees, and the Mayor's town projects, including a lift with five stations. The screen shows the next upgrade worth saving for, or you can pick your own. After an ending, New Tide starts the island over and pays out Tide Pearls.
- **A town that talks**: Marge, Dex, Finch, Juni, Mayor Pudge, Captain Pike, Pebble and Nana, in twelve journal pages. Every line is voiced.

## Your first sale

Walk down the boardwalk stairs and through the gap in the rope into Lot 9. Aim at **Dig here** and hold the dig button until the sea glass goes into your pack. You can check its value in the Field Book.

Go back up the stairs and turn left. Face Marge under the **Shell & Sell** sign, press **E** (controller **X**, or tap the hand), then choose **Sell everything**. Professor Finch takes relics at the museum.

New games guide you through that trip. Open **Pause → How to play** to skip the tutorial or turn it back on in any save.

## Controls

The game shows the right buttons for a keyboard, a controller or a touch screen, and you can switch at any time.

| Action | Keyboard and mouse | Controller |
| --- | --- | --- |
| Walk, jump, run | W A S D or the arrow keys, Space, Shift | Left stick, A, push the stick all the way |
| Climb a wall you've dug, or fly the jetpack | Hold Space against the wall, or in the air | Hold A against the wall, or in the air |
| Look around | Mouse | Right stick |
| Dig | Left mouse button | Right trigger |
| Use the selected gadget | Right mouse button | Left trigger |
| Talk, open, use | E | X |
| Crouch | Ctrl or C | B, or press the right stick |
| Pick a gadget | 1 to 9 and 0, or the mouse wheel | Bumpers |
| Field book: pack, knacks, charms, journal | Tab | Y |
| Pause and settings | Esc | Menu |
| Navigate menus, select, go back | Arrow keys, Enter, Esc | D-pad or left stick, A, B |
| Switch menu tabs | Page Up / Page Down | Bumpers or triggers |

Shops open when you talk to their owner. The game saves by itself.

## Change the game

You need [Unity 6000.3.29f1](https://unity.com/releases/editor/archive). Open the `game` folder in Unity Hub, open `Assets/Scenes/Game.unity` and press Play. The **Burrowbay** menu builds each version.

To check menu input, the first sale, saving and digging against the game scene, run the following from the repository root. It uses a temporary save slot and exits with a nonzero status if a check fails.

```sh
Unity -batchmode -nographics -projectPath game -executeMethod BB.EditorTools.PlayChecks.Run
```

To change a model you also need [Blender 5](https://www.blender.org/download/). Every model is made by a Python script in `art/blender`:

```sh
blender -b --factory-startup -P art/blender/char_marge.py
```

Then choose **Burrowbay > Build Scene and Library** in Unity. This makes the whole scene again, so edits made to the scene by hand are lost.

The voices, sound effects and music are made with [ElevenLabs](https://elevenlabs.io) by the scripts in `art/audio`. They read your API key from the `ELEVENLABS_API_KEY` environment variable, and each script explains how to run it at the top:

```sh
uv run python art/audio/voices.py json                              # dialog.json from lines.py
ELEVENLABS_API_KEY=... uv run python art/audio/voices.py record marge
```

| Where | What |
| --- | --- |
| `game/Assets/Scripts/Terrain` | The ground: what's buried where, how it's carved and how it's drawn |
| `game/Assets/Scripts/Core/Content.cs` | Every ore, relic, upgrade, charm, knack, project and recipe |
| `game/Assets/Scripts/Dev/Bot.cs` | The robot that plays the whole game to check the pacing |
| `art/blender` | Scripts for every model, and notes on how they're built |
| `art/textures` | Scripts for the strata textures |
| `art/audio` | Scripts and notes for the voices, sound and music. Every line of dialogue is in `lines.py` |
| `site/` | The website |

[docs/DESIGN.md](docs/DESIGN.md) explains how it fits together. It has spoilers.

## Release a version

Push a tag such as `v1.2` and GitHub builds the Windows, Mac, Linux and web versions into a draft release. Those builds don't have the recorded soundtrack, which isn't in the repository, so build on a computer that has it to include it. Unity needs a license to build, so add these secrets under **Settings > Secrets and variables > Actions**.

- `UNITY_LICENSE`: the text inside your `Unity_lic.ulf` file. The [GameCI guide](https://game.ci/docs/github/activation) shows how to get one for free.
- `UNITY_EMAIL` and `UNITY_PASSWORD`: your Unity account.

When you publish the release, the website picks up the web version from `Burrowbay-Web.zip`. To show a trailer, put `trailer.mp4` in `site/media`, or in a release called `trailer`.

### iPhone and iPad

**Burrowbay > Build > iPhone and iPad** makes an Xcode project in `Builds/iOS`. From the command line, set `BB_TEAM` to your Apple team ID and `BB_BUILD` to a new build number first:

```sh
BB_TEAM=ABCDE12345 BB_BUILD=3 Unity -batchmode -quit -buildTarget iOS -projectPath game -executeMethod BB.EditorTools.Builder.Ios
```

Archive it in Xcode and upload it to TestFlight from the Organizer. Set `BB_SIM=1` to build for the simulator instead. Phones get their own graphics level, chosen in `Core/Lite.cs`, and the same applies to phones in a browser. Start the desktop game with `-bb-phone` to see what they see. When the public TestFlight link is ready, put it in `TESTFLIGHT` at the top of `site/app.js`.

### Android

**Burrowbay > Build > Android** makes `Builds/Android/Burrowbay.apk`. Set `BB_BUILD` to a higher number for each release so phones accept it as an update (1.1 was 2). To sign it with your own key instead of Unity's debug key, also set `BB_KEYSTORE`, `BB_KEY_ALIAS` and `BB_KEYSTORE_PASS`:

```sh
BB_BUILD=3 BB_KEYSTORE=~/keys/bb.keystore BB_KEY_ALIAS=bb BB_KEYSTORE_PASS=... Unity -batchmode -quit -buildTarget Android -projectPath game -executeMethod BB.EditorTools.Builder.Android
```

Upload it to the release as `Burrowbay-Android.apk`, the name the website links to. Keep the key safe: Android only installs an update signed with the same key.

### Sign the Mac version

You need a **Developer ID Application** certificate, the Xcode command-line tools and [uv](https://docs.astral.sh/uv/). Extract `mac.tar` from the draft release, or build the app yourself, then run:

```sh
export MAC_SIGN_IDENTITY='Developer ID Application: Your Name (TEAMID)'
bash macos/release.sh 'Builds/Burrowbay.app' build/release --keychain-profile YOUR_PROFILE
```

`--keychain-profile` is the Apple sign-in you saved with `xcrun notarytool store-credentials`. Without it the game is signed but not notarized, and Macs warn people the first time they open it. Upload `Burrowbay-Mac.dmg` and `Burrowbay-Mac.zip` to the release.

## License

The code is under the [MIT license](LICENSE). The models, textures and pictures are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), so you can use them anywhere if you credit Burrowbay. Some things have their own terms:

- **The recorded soundtrack** was made with [ElevenLabs](https://elevenlabs.io/terms-of-use), which allows it in the game but not as separate files, so it isn't in this repository. Without it the game is just quieter. `art/audio/music.py` can record a new one.
- **Voices and sound effects** were made with [ElevenLabs](https://elevenlabs.io/terms-of-use). Use them in this game and versions of it, not as a separate sound library.
- **Fonts**: Lilita One and Nunito are under the [Open Font License](https://openfontlicense.org).

Created in [T3 Code](https://t3.codes).
