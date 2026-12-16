using System.Collections;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace BB.EditorTools
{
    /// Batch-mode regression run against the real scene, CharacterController, UI and input events.
    /// Unity -batchmode -nographics -projectPath game -executeMethod BB.EditorTools.PlayChecks.Run
    public static partial class PlayChecks
    {
        public static void Run()
        {
            if (!Application.isBatchMode) throw new System.InvalidOperationException("Run PlayChecks in batch mode.");
            EditorSceneManager.OpenScene("Assets/Scenes/Game.unity");
            SessionState.SetBool("BB.checks", true);
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        static void Watch()
        {
            if (!Application.isBatchMode) return;
            EditorApplication.playModeStateChanged += mode =>
            {
                if (mode != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool("BB.checks", false)) return;
                SessionState.EraseBool("BB.checks");
                Saves.Slot = "check-" + System.Guid.NewGuid().ToString("N");
                Application.logMessageReceived += (_, _, type) =>
                {
                    if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert) failed = true;
                };
                double deadline = EditorApplication.timeSinceStartup + 400;
                EditorApplication.update += () => { if (EditorApplication.timeSinceStartup > deadline) EditorApplication.Exit(2); };
                Game.I.StartCoroutine(Check());
            };
        }

        static bool failed;
        static void Expect(bool ok, string message)
        {
            if (!ok) Debug.LogError("[check] " + message);
            else Debug.Log("[check] passed " + message);
        }

        static IEnumerator Frames(int n)
        {
            while (n-- > 0) yield return null;
        }

        static IEnumerator Check()
        {
            Time.captureDeltaTime = 1 / 30f;
            var g = Game.I;
            var p = g.P;
            var ground = g.G;
            var root = Ui.I.doc.rootVisualElement;
            bool Labelled(string text) => root.Query<Label>().ToList().Any(l => l.text.Contains(text));
            yield return null;
            Random.InitState(128);
            Ui.Play(true);
            yield return Frames(50);
            Expect(g.Playing && Game.S.tutorial && Labelled("Find Lot 9"), "new game starts guided");

            InputSystem.settings = Object.Instantiate(InputSystem.settings);
            InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            var keyboard = InputSystem.AddDevice<Keyboard>();
            var pad = InputSystem.AddDevice<Gamepad>();
            IEnumerator KeyPress(Key key)
            {
                InputSystem.QueueStateEvent(keyboard, new KeyboardState(key));
                yield return Frames(2);
                InputSystem.QueueStateEvent(keyboard, new KeyboardState());
                yield return Frames(2);
            }
            IEnumerator Press(GamepadButton button)
            {
                InputSystem.QueueStateEvent(pad, new GamepadState().WithButton(button));
                yield return Frames(2);
                InputSystem.QueueStateEvent(pad, new GamepadState());
                yield return Frames(2);
            }
            yield return KeyPress(Key.Tab);
            Expect(Ui.Paused && Labelled("Field Book") && Labelled("Shell & Sell"), "Tab opens the pack with selling directions");
            yield return KeyPress(Key.PageDown);
            Expect(root.Q("tab-knacks")?.ClassListContains("on") == true, "keyboard switches tabs");
            yield return KeyPress(Key.Tab);
            Expect(!Ui.Open && !Ui.Paused, "second Tab returns to play");
            yield return KeyPress(Key.Escape);
            Expect(Ui.Paused && Labelled("How to play"), "Escape opens pause");
            yield return Press(GamepadButton.East);
            Expect(!Ui.Open, "controller back");
            yield return Press(GamepadButton.North);
            Expect(Ui.Paused && Labelled("Knacks"), "controller opens book");
            yield return Press(GamepadButton.North);
            yield return Press(GamepadButton.Start);
            Expect(Ui.Paused && Labelled("Resume"), "controller opens pause");
            yield return Press(GamepadButton.Start);
            Expect(!Ui.Open && Time.timeScale == 1, "resume restores time");

            var screen = InputSystem.AddDevice<Touchscreen>();
            IEnumerator Tap(string button)
            {
                In.Pick(Device.Touch);
                yield return Frames(4);
                var point = root.Q(className: "t-" + button).worldBound.center;
                var size = root.panel.visualTree.worldBound.size;
                var touch = new TouchState { touchId = 1, phase = UnityEngine.InputSystem.TouchPhase.Began,
                    position = new Vector2(Screen.width * point.x / size.x, Screen.height * (1 - point.y / size.y)) };
                InputSystem.QueueStateEvent(screen, touch);
                yield return null;
                touch.phase = UnityEngine.InputSystem.TouchPhase.Ended;
                InputSystem.QueueStateEvent(screen, touch);
                yield return Frames(3);
            }
            yield return Tap("shop");
            Expect(Ui.Paused && Labelled("Field Book"), "touch book button");
            Ui.Close();
            yield return Tap("pause");
            Expect(Ui.Paused && Labelled("How to play"), "touch pause button");
            Ui.Close();
            Ui.Show("guide");
            yield return Frames(4);
            yield return Press(GamepadButton.South);
            Expect(!Ui.Open && !Game.S.tutorial, "skip tutorial");
            Ui.Show("guide");
            yield return Frames(4);
            yield return Press(GamepadButton.South);
            Expect(!Ui.Open && Game.S.tutorial, "replay tutorial");

            // Walk from spawn, hit the marked spot with the starter tool and reload with ore in the pack.
            In.Bot = true;
            In.bMove = Vector2.up;
            for (int i = 0; i < 120 && p.transform.position.z > 13.5f; i++) yield return null;
            In.bMove = Vector2.zero;
            yield return Frames(8);
            var aim = (Vector3)g.F.FirstGlass.p + Vector3.up * .42f - g.Cam.transform.position;
            p.pitch = Vector3.Angle(Vector3.forward * -1, aim);
            In.bFire = true;
            yield return null;
            In.bFire = false;
            yield return Frames(10);
            Expect(Game.S.Taken(g.F.FirstGlass.id) && Game.S.pack.Contains("ore_sea_glass"), "one scoop collects the marked glass");
            g.Save();
            g.Begin(false);
            yield return Frames(25);
            Expect(Game.S.tutorial && Game.S.pack.Count > 0 && Game.S.Taken(g.F.FirstGlass.id), "continue preserves tutorial progress");
            p.yaw = 0;
            In.bMove = Vector2.up;
            for (int i = 0; i < 120 && p.transform.position.z < 29; i++) yield return null;
            p.yaw = -90;
            for (int i = 0; i < 130 && p.transform.position.x > -7.2f; i++) yield return null;
            In.bMove = Vector2.zero;
            yield return Frames(6);
            Expect(Interact.Current?.Label().Contains("Marge") == true, "walk up the stairs and turn left to reach Marge");
            In.Bot = false;
            yield return KeyPress(Key.E);
            Expect(Ui.ShopOpen && Labelled("Sell everything"), "E opens Shell & Sell");
            var value = g.PackWorth;
            yield return Press(GamepadButton.South);
            Expect(value > 0 && Game.S.soldTotal == value && Game.S.pack.Count == 0 && Labelled("Sold for") && !Game.S.tutorial,
                   "sale pays once and completes the guide");
            Ui.Close();
            g.Begin(false);
            yield return Frames(10);
            Expect(!Game.S.tutorial && Game.S.soldTotal == value, "completion survives a reload");

            In.Bot = true;
            g.God = true;
            p.Place(new Vector3(-8, .6f, -8), 180);
            yield return Frames(30);
            p.pitch = 88;
            int bites = 0;
            void CountBite(Ground.Dug result, Vector3 centre) { if (result.Removed > 0) bites++; }
            p.OnDig += CountBite;
            for (int i = 0; i < 2; i++)
            {
                In.bFire = true;
                yield return null;
                In.bFire = false;
                yield return Frames(24);
            }
            p.OnDig -= CountBite;
            Expect(bites == 2, "separate taps each dig once after the tool cools down");

            Time.captureDeltaTime = 1 / 18f;
            foreach (float x in new[] { 0f, -4f, 8.125f })
            {
                p.Place(new Vector3(x, .7f, 4.128f), 180);
                yield return Frames(15);
                p.pitch = 88;
                In.bFire = true;
                bool clear = true;
                for (int i = 0; i < 300 && p.Depth < 10.5f; i++)
                {
                    yield return null;
                    if (ground.Solid(p.transform.position + Vector3.up * .3f)) clear = false;
                }
                In.bFire = false;
                yield return Frames(10);
                Expect(clear && p.grounded && p.Depth > 10 && p.Depth < 14, $"shaft at {x} crosses seams and stops on its floor ({p.Depth:0.0} m, clear {clear}, grounded {p.grounded})");
            }

            Time.captureDeltaTime = 1 / 9f;
            float bottom = p.Depth;
            p.Place(new Vector3(8.125f, 3, 4.128f), 0);
            yield return Frames(4);
            Ui.Pause();
            var held = p.transform.position;
            yield return Frames(5);
            Expect(p.transform.position == held, "pause mid-fall");
            Ui.Close();
            yield return Frames(20);
            Expect(p.grounded && Mathf.Abs(p.Depth - bottom) < .2f, "fast fall lands on the same floor");

            p.Place(new Vector3(8.5f, .6f, 8.5f), 0);
            yield return Frames(30);
            var floor = p.transform.position;
            var cols = ground.GetComponentsInChildren<MeshCollider>().Where(c => c.enabled && c.bounds.SqrDistance(floor) < 1).ToArray();
            foreach (var c in cols) c.enabled = false;
            yield return Frames(8);
            Expect(cols.Length > 0 && cols.All(c => c.enabled && c.sharedMesh) && p.grounded && Mathf.Abs(p.transform.position.y - floor.y) < .1f,
                   "missing colliders are rebuilt before movement");
            if (Game.S.pack.Count == 0) Game.S.pack.Add("ore_sea_glass");
            var kept = Game.S.pack.ToArray();
            p.Place(new Vector3(8.5f, -65, 8.5f), 0);
            yield return Frames(30);
            Expect(p.Depth == 0 && p.grounded && Game.S.pack.SequenceEqual(kept) && Game.S.blackouts == 0, "buried position recovers with pack intact");

            // The sphere only touches the chunk below it at a point. It used to emit an invalid collider there.
            var chamber = new Vector3(2, -62, 2);
            ground.Carve(chamber, 2, 99, true);
            p.Place(chamber, 0);
            yield return Frames(40);
            var below = ground.GetComponentsInChildren<MeshCollider>().Single(c => c.transform.position == new Vector3(0, -68, 0));
            Expect(!below.enabled && p.grounded && Mathf.Abs(p.Depth - 64) < .2f, "tangent cut leaves no degenerate collider");

            // Start above the streaming range of a new floor and fall at terminal speed across multiple seams.
            var floorAt = new Vector3(-8, -996, -12);
            ground.Carve(floorAt + Vector3.up * 1.5f, 1.5f, 99, true, sweep: Vector3.up * 60);
            p.Place(floorAt + Vector3.up * 58.5f, 0);
            float fastest = 0;
            for (int i = 0; i < 150 && !p.grounded; i++)
            {
                Talk.Stop();
                yield return null;
                fastest = Mathf.Max(fastest, -p.vel.y);
            }
            Expect(fastest > 45 && p.grounded && Vector3.Distance(p.transform.position, floorAt) < .3f,
                   "long drop lands on the freshly streamed floor near bedrock");

            Saves.Wipe();
            yield return Feel();
            Debug.Log(failed ? "[check] FAILED" : "[check] PASS");
            EditorApplication.Exit(failed ? 1 : 0);
        }
    }
}
