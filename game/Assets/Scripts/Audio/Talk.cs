using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace BB
{
    /// Everyone's lines. A beat id like "marge.greet" plays one of marge.greet.1…N; a scene like "ch.arrival" plays
    /// ch.arrival.1, .2, … in order. Text comes from Resources/Dialog/dialog.json, voices from Resources/Voice/<id>.
    public class Talk : MonoBehaviour
    {
        [Serializable] public class Line { public string id, who, text, mood; }
        [Serializable] class File { public Line[] lines; }

        public static Talk I;
        static Dictionary<string, Line> byId;
        static Dictionary<string, List<Line>> byBeat;
        public static readonly Dictionary<string, string> Names = new Dictionary<string, string>
        {
            ["pike"] = "Captain Pike", ["marge"] = "Marge", ["dex"] = "Dex", ["finch"] = "Prof. Finch", ["juni"] = "Juni",
            ["mayor"] = "Mayor Pudge", ["pebble"] = "Pebble", ["nana"] = "Nana Ottilie", ["hum"] = "???",
        };

        readonly Queue<(List<Line> lines, Action done, bool block)> queue = new Queue<(List<Line>, Action, bool)>();
        List<Line> playing;
        int at;
        float lineT, lineLen;
        Action onDone;
        bool blocking;
        AudioSource voice;
        public bool Busy => playing != null;
        public bool Blocking => playing != null && blocking;
        public static Line Current => I && I.playing != null && I.at < I.playing.Count ? I.playing[I.at] : null;
        public static float Progress => I && I.lineLen > 0 ? Mathf.Clamp01(I.lineT / I.lineLen) : 0;
        public static event Action<Line> LineStarted;
        public static event Action Ended;

        public static void Boot()
        {
            if (I) return;
            I = new GameObject("Talk").AddComponent<Talk>();
            DontDestroyOnLoad(I.gameObject);
            I.voice = I.gameObject.AddComponent<AudioSource>();
            I.voice.playOnAwake = false; I.voice.spatialBlend = 0; I.voice.priority = 1;
            Load();
        }

        static void Load()
        {
            byId = new Dictionary<string, Line>();
            byBeat = new Dictionary<string, List<Line>>();
            var ta = Resources.Load<TextAsset>("Dialog/dialog");
            if (!ta) return;
            var f = JsonUtility.FromJson<File>(ta.text);
            if (f?.lines == null) return;
            foreach (var l in f.lines)
            {
                byId[l.id] = l;
                int dot = l.id.LastIndexOf('.');
                if (dot < 0) continue;
                string beat = l.id.Substring(0, dot);
                if (!byBeat.TryGetValue(beat, out var list)) byBeat[beat] = list = new List<Line>();
                list.Add(l);
            }
            foreach (var l in byBeat.Values) l.Sort((a, b) => Num(a.id).CompareTo(Num(b.id)));
        }
        static int Num(string id) { int.TryParse(id.Substring(id.LastIndexOf('.') + 1), out int n); return n; }

        public static List<Line> LinesOf(string beat) => byBeat != null && byBeat.TryGetValue(beat, out var l) ? l : new List<Line>();
        public static string NameOf(string who) => who != null && Names.TryGetValue(who, out var n) ? n : who;
        public static bool Has(string beat) => byBeat != null && byBeat.ContainsKey(beat);

        /// One random line of a bark. Skipped if someone is already talking, unless `queue` is set.
        public static void Bark(string beat, bool queue = false)
        {
            if (!I || !Has(beat)) return;
            if (I.Busy && !queue) return;
            var l = byBeat[beat];
            I.Enqueue(new List<Line> { l[UnityEngine.Random.Range(0, l.Count)] }, null, false);
        }

        /// Every line of a scene in order. `block` stops the player moving (cutscenes).
        public static void Scene(string beat, Action done = null, bool block = false)
        {
            if (!I || !Has(beat)) { done?.Invoke(); return; }
            I.Enqueue(byBeat[beat], done, block);
        }

        void Enqueue(List<Line> l, Action done, bool block)
        {
            queue.Enqueue((l, done, block));
            if (playing == null) Next();
        }

        void Next()
        {
            if (queue.Count == 0) { playing = null; blocking = false; In.Scene = false; Ended?.Invoke(); return; }
            var q = queue.Dequeue();
            playing = q.lines; onDone = q.done; blocking = q.block; at = -1;
            In.Scene = blocking;
            Advance();
        }

        public static void Skip() { if (I && I.playing != null) I.Advance(); }
        public static void Stop()
        {
            if (!I) return;
            I.queue.Clear();
            I.voice.Stop();
            I.playing = null; I.blocking = false; In.Scene = false;
        }

        void Advance()
        {
            at++;
            voice.Stop();
            if (playing == null || at >= playing.Count)
            {
                var d = onDone;
                playing = null;
                d?.Invoke();
                Next();
                return;
            }
            var l = playing[at];
            var clip = Resources.Load<AudioClip>("Voice/" + l.id);
            lineT = 0;
            lineLen = clip ? clip.length + .45f : Mathf.Clamp(l.text.Length * .06f + 1.1f, 2, 7);
            if (clip)
            {
                voice.clip = clip;
                voice.volume = Settings.Voice;
                voice.pitch = 1;
                voice.Play();
            }
            Music.Duck(lineLen);
            LineStarted?.Invoke(l);
        }

        void Update()
        {
            if (playing == null) return;
            lineT += Time.unscaledDeltaTime;
            if (lineT >= lineLen) Advance();
        }

        /// How loud the speaker is right now (for mouth movement).
        public static float Loudness
        {
            get
            {
                if (!I || !I.voice.isPlaying) return Current != null ? (Mathf.Sin(Time.time * 18) * .5f + .5f) * .6f : 0;
                var data = new float[128];
                I.voice.GetOutputData(data, 0);
                float s = 0;
                foreach (var d in data) s += d * d;
                return Mathf.Clamp01(Mathf.Sqrt(s / data.Length) * 6);
            }
        }
    }
}
