using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// The score. Crossfades between the beach, each stratum, the shops and the finale; ducks under dialogue and stingers.
    /// Tracks are found in the library (Assets/Score, recorded with ElevenLabs) — without them the game is just quieter.
    public class Music : MonoBehaviour
    {
        static Music I;
        AudioSource a, b, amb1, amb2, sting;
        string current, currentAmb;
        float duck = 1, duckT;
        public static string Want, WantAmb;

        public static void Boot()
        {
            if (I) return;
            I = new GameObject("Music").AddComponent<Music>();
            DontDestroyOnLoad(I.gameObject);
            AudioSource Src(bool loop)
            {
                var s = I.gameObject.AddComponent<AudioSource>();
                s.loop = loop; s.playOnAwake = false; s.spatialBlend = 0; s.volume = 0; s.priority = 0;
                return s;
            }
            I.a = Src(true); I.b = Src(true); I.amb1 = Src(true); I.amb2 = Src(true); I.sting = Src(false);
        }

        static AudioClip Find(string id) => Perf.Took("music " + id, () => Load(id));
        static AudioClip Load(string id)
        {
            var c = Lib.Clip(id);
            if (!c) c = Resources.Load<AudioClip>("Score/" + id);
            if (!c) c = Resources.Load<AudioClip>("Audio/" + id);
            return c;
        }

        /// Plays a short cue over the music, which dips out of the way.
        public static void Sting(string id, float vol = .9f)
        {
            if (!I) return;
            var c = Find(id);
            if (!c) return;
            I.sting.clip = c;
            I.sting.volume = vol * Settings.Music;
            I.sting.Play();
            I.duckT = Mathf.Max(I.duckT, c.loadState == AudioDataLoadState.Loaded ? c.length * .8f : 3);
        }

        /// Holds the music down for a while (a line of dialogue).
        public static void Duck(float seconds) { if (I) I.duckT = Mathf.Max(I.duckT, seconds); }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            duckT -= dt;
            duck = Mathf.MoveTowards(duck, duckT > 0 ? .45f : 1, dt * (duckT > 0 ? 3 : .6f));
            if (Want != current)
            {
                var c = Want == null ? null : Find(Want);
                if (c || Want == null)
                {
                    current = Want;
                    (a, b) = (b, a);   // a is the new one, b fades out
                    a.clip = c;
                    a.volume = 0;
                    if (c) { a.time = 0; a.Play(); }
                }
                else current = Want;   // missing track: keep what's playing
            }
            float mv = Settings.Music * .8f * duck;
            a.volume = Mathf.MoveTowards(a.volume, a.clip ? mv : 0, dt * .35f);
            b.volume = Mathf.MoveTowards(b.volume, 0, dt * .3f);
            if (b.volume <= 0 && b.isPlaying) b.Stop();
            if (Mathf.Abs(a.volume - mv) < .02f) a.volume = mv;

            if (WantAmb != currentAmb)
            {
                currentAmb = WantAmb;
                (amb1, amb2) = (amb2, amb1);
                var c = WantAmb == null ? null : Find(WantAmb);
                amb1.clip = c; amb1.volume = 0;
                if (c) amb1.Play();
            }
            float av = Settings.Sfx * .55f;
            amb1.volume = Mathf.MoveTowards(amb1.volume, amb1.clip ? av : 0, dt * .4f);
            amb2.volume = Mathf.MoveTowards(amb2.volume, 0, dt * .4f);
            if (amb2.volume <= 0 && amb2.isPlaying) amb2.Stop();
        }
    }
}
