using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BB
{
    /// Keeps the game smooth. When frames keep taking too long, the picture is drawn a little smaller and with fewer bundles,
    /// one step at a time, and after a good while it tries going back up. A step down that does not help is undone: the screen
    /// itself may only run at 30.
    public class AutoQuality : MonoBehaviour
    {
        static readonly float[] Scale = { 1, .88f, .77f, .67f, .58f }, Detail = { 1, .85f, .72f, .6f, .5f };
        const float Slow = 1 / 47f;
        /// The most pixels a phone should draw for the room. Menus and text are always drawn at full size on top.
        static float PhonePixels => Application.platform == RuntimePlatform.WebGLPlayer ? 1.45e6f : 1.8e6f;

        public static int Step { get; private set; }
        static float fullScale = -1;
        static UniversalRenderPipelineAsset Rp => GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;

        static AutoQuality I;
        float time, wait = 5;
        int frames, width, height;

        void Start()
        {
            I = this;
            // Always 1: the editor keeps runtime changes to the asset between play sessions, so reading it back
            // compounded every session's step down until the picture was drawn at a tenth of the size.
            fullScale = 1;
            if (Lite.On) wait = 2;
            ApplyNow();
        }
        void Update()
        {
            if (Screen.width != width || Screen.height != height) ApplyNow(); // turned, unfolded, or a new window size
            float dt = Time.unscaledDeltaTime;
            if (In.Bot || !Application.isFocused || dt > .25f)
            {
                time = frames = 0;
                return;
            }
            if ((wait -= dt) > 0) return;
            time += dt;
            frames++;
            if (time < 2) return;
            if (Judge(time / frames))
            {
                wait = .5f;
                ApplyNow();
            }
            time = frames = 0;
        }

        static float before;
        static int rest, good, patience = 20;
        static bool tried;
        /// Takes the average frame time over two seconds and says whether the quality changed.
        public static bool Judge(float frame)
        {
            if (before > 0)
            {
                bool helped = frame <= before * .95f;
                before = 0;
                if (!helped)
                {
                    Step--;
                    rest = 45; // a minute and a half: a phone that has warmed up by then may need it after all
                    return true;
                }
            }
            if (rest > 0)
            {
                rest--;
                return false;
            }
            if (frame < Slow)
            {
                if (tried && good > 3) tried = false;
                if (++good < patience || Step == 0) return false;
                good = 0;
                tried = true;
                Step--;
                return true;
            }
            good = 0;
            if (Step >= Scale.Length - 1) return false;
            if (tried)
            {
                // It only just coped before, so leave it longer next time.
                tried = false;
                patience = Mathf.Min(patience * 2, 300);
            }
            else
                before = frame;
            Step++;
            return true;
        }
        public static void Forget()
        {
            Step = rest = good = 0;
            patience = 20;
            before = 0;
            tried = false;
        }
        /// For tests: the share of the pixels still drawn.
        public static float Pixels => Scale[Step] * Scale[Step];
        /// Re-applies after the player changes the quality setting.
        public static void Apply() { if (I) I.ApplyNow(); }
        void ApplyNow()
        {
            width = Screen.width;
            height = Screen.height;
            float q = Settings.Quality < .5f ? .75f : Settings.Quality < 1.5f ? .9f : 1;
            if (Rp)
            {
                Rp.renderScale = fullScale * Scale[Step] * Fit(width, height) * q;
                Rp.shadowDistance = Settings.Quality < .5f ? 25 : Settings.Quality < 1.5f ? 45 : 70;
            }
        }
        /// Modern phone screens have far more pixels than their chips can fill with a busy room.
        public static float Fit(float w, float h) => Lite.On ? Mathf.Clamp(Mathf.Sqrt(PhonePixels / (w * h)), .35f, 1) : 1;
        void OnDestroy()
        {
            if (Rp && fullScale > 0) Rp.renderScale = fullScale;
        }
    }
}
