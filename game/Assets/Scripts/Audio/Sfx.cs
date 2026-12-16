using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// Sound effects by name. "dig_sand" plays one of dig_sand_1…_4 if they exist. Missing sounds are skipped quietly.
    public class Sfx : MonoBehaviour
    {
        static Sfx I;
        readonly Dictionary<string, AudioClip[]> clips = new Dictionary<string, AudioClip[]>();
        readonly List<AudioSource> pool = new List<AudioSource>();
        readonly Dictionary<string, AudioSource> loops = new Dictionary<string, AudioSource>();
        readonly Dictionary<string, float> lastPlayed = new Dictionary<string, float>();
        readonly Dictionary<string, int> lastPick = new Dictionary<string, int>();
        readonly Queue<(string id, Vector3 at, float vol, float pitch)> chimes = new Queue<(string, Vector3, float, float)>();
        float chimeT;
        Transform ears;

        public static void Boot(Transform listener)
        {
            if (I) return;
            I = new GameObject("Sfx").AddComponent<Sfx>();
            DontDestroyOnLoad(I.gameObject);
            I.ears = listener;
        }

        AudioClip[] Get(string id)
        {
            if (clips.TryGetValue(id, out var c)) return c;
            return Perf.Took("sound " + id, () => Load(id));
        }
        AudioClip[] Load(string id)
        {
            var l = new List<AudioClip>();
            var one = Resources.Load<AudioClip>("Audio/" + id);
            if (one) l.Add(one);
            for (int i = 1; i <= 6; i++)
            {
                var v = Resources.Load<AudioClip>($"Audio/{id}_{i}");
                if (v) l.Add(v);
                else if (i > 1) break;
            }
            return clips[id] = l.ToArray();
        }
        public static bool Exists(string id) => I && I.Get(id).Length > 0;

        AudioSource Free()
        {
            foreach (var s in pool) if (!s.isPlaying) return s;
            if (pool.Count >= 48) return pool[Random.Range(0, pool.Count)];
            var go = new GameObject("sfx");
            go.transform.SetParent(transform);
            var a = go.AddComponent<AudioSource>();
            a.playOnAwake = false;
            a.dopplerLevel = 0;
            a.rolloffMode = AudioRolloffMode.Linear;
            a.minDistance = 2; a.maxDistance = 40;
            pool.Add(a);
            return a;
        }

        /// Plays at a place in the world, or flat (UI) when pos is null.
        public static AudioSource Play(string id, Vector3? pos = null, float vol = 1, float pitch = 1, float gap = .03f)
        {
            if (!I) return null;
            var cs = I.Get(id);
            if (cs.Length == 0) return null;
            if (I.lastPlayed.TryGetValue(id, out var t) && Time.unscaledTime - t < gap) return null;
            I.lastPlayed[id] = Time.unscaledTime;
            // never the same variant twice in a row
            int k = Random.Range(0, cs.Length);
            if (cs.Length > 1 && I.lastPick.TryGetValue(id, out var lp) && lp == k) k = (k + 1) % cs.Length;
            I.lastPick[id] = k;
            var a = I.Free();
            a.clip = cs[k];
            a.volume = vol * Settings.Sfx;
            a.pitch = pitch;
            a.loop = false;
            if (pos.HasValue && I.ears)
            {
                a.spatialBlend = .85f;
                a.transform.position = pos.Value;
            }
            else a.spatialBlend = 0;
            a.Play();
            return a;
        }

        /// For finds. A bite that frees a whole vein plays them one after another, up the scale, instead of all in the same instant
        /// (sixteen at once came out far past full volume). Past a handful the rest stay quiet, but a gem always gets heard.
        public static void Chime(string id, Vector3 at, float vol, float pitch, bool gem)
        {
            if (I && I.chimes.Count < (gem ? 9 : 6)) I.chimes.Enqueue((id, at, vol, pitch));
        }
        void Update()
        {
            if (chimes.Count == 0 || Time.unscaledTime < chimeT) return;
            chimeT = Time.unscaledTime + .055f;
            var c = chimes.Dequeue();
            Play(c.id, c.at, c.vol, c.pitch, 0);
        }
        public static int Waiting => I ? I.chimes.Count : 0;

        /// A sound that keeps going while vol > 0 (motors, alarms, jetpack). Fades in and out by itself.
        public static void Loop(string id, float vol, Vector3? pos = null, float pitch = 1)
        {
            if (!I) return;
            if (!I.loops.TryGetValue(id, out var a))
            {
                if (vol <= 0) return;
                var cs = I.Get(id);
                if (cs.Length == 0) { I.loops[id] = null; return; }
                var go = new GameObject("loop " + id);
                go.transform.SetParent(I.transform);
                a = go.AddComponent<AudioSource>();
                a.clip = cs[0]; a.loop = true; a.volume = 0; a.playOnAwake = false; a.dopplerLevel = 0;
                a.rolloffMode = AudioRolloffMode.Linear; a.minDistance = 3; a.maxDistance = 40;
                I.loops[id] = a;
            }
            if (!a) return;
            float target = vol * Settings.Sfx;
            a.volume = Mathf.MoveTowards(a.volume, target, Time.unscaledDeltaTime * 3);
            a.pitch = Mathf.Lerp(a.pitch, pitch, Time.unscaledDeltaTime * 6);
            a.spatialBlend = pos.HasValue ? .7f : 0;
            if (pos.HasValue) a.transform.position = pos.Value;
            if (a.volume > .001f && !a.isPlaying) a.Play();
            else if (a.volume <= .001f && a.isPlaying) a.Stop();
        }

        public static void StopAll()
        {
            if (!I) return;
            I.chimes.Clear();
            foreach (var s in I.pool) s.Stop();
            foreach (var l in I.loops.Values) if (l) { l.Stop(); l.volume = 0; }
        }
    }
}
