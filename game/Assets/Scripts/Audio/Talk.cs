using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Networking;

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

        readonly Queue<(List<Line> lines, Action done, bool block, int freeAt, Action onFree)> queue = new Queue<(List<Line>, Action, bool, int, Action)>();
        int freeAt; Action onFree;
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
            I.Enqueue(new List<Line> { I.Draw(beat) }, null, false);
        }

        // each beat deals its lines like a shuffled deck: no line comes round again until the rest have played,
        // and a fresh deck never starts with the line that ended the last one
        readonly Dictionary<string, List<int>> decks = new Dictionary<string, List<int>>();
        readonly Dictionary<string, int> lastDealt = new Dictionary<string, int>();
        Line Draw(string beat)
        {
            var l = byBeat[beat];
            if (!decks.TryGetValue(beat, out var deck)) decks[beat] = deck = new List<int>();
            if (deck.Count == 0)
            {
                for (int i = 0; i < l.Count; i++) deck.Add(i);
                for (int i = deck.Count - 1; i > 0; i--) { int j = UnityEngine.Random.Range(0, i + 1); (deck[i], deck[j]) = (deck[j], deck[i]); }
                if (deck.Count > 1 && lastDealt.TryGetValue(beat, out var last) && deck[^1] == last) (deck[0], deck[^1]) = (deck[^1], deck[0]);
            }
            int k = deck[^1];
            deck.RemoveAt(deck.Count - 1);
            lastDealt[beat] = k;
            return l[k];
        }

        /// Every line of a scene in order. `block` stops the player moving (cutscenes).
        /// With `freeAfter` > 0 a blocking scene lets the player go after that many lines (calling `onFree`)
        /// and the rest plays on while they walk.
        public static void Scene(string beat, Action done = null, bool block = false, int freeAfter = 0, Action onFree = null)
        {
            if (!I || !Has(beat)) { onFree?.Invoke(); done?.Invoke(); return; }
            I.Enqueue(byBeat[beat], done, block, freeAfter, onFree);
        }

        void Enqueue(List<Line> l, Action done, bool block, int freeAfter = 0, Action free = null)
        {
            foreach (var x in l) Fetch(x.id);
            queue.Enqueue((l, done, block, freeAfter, free));
            if (playing == null) Next();
        }

        void Next()
        {
            if (queue.Count == 0) { playing = null; blocking = false; In.Scene = false; Ended?.Invoke(); return; }
            var q = queue.Dequeue();
            playing = q.lines; onDone = q.done; blocking = q.block; at = -1; freeAt = q.freeAt; onFree = q.onFree;
            In.Scene = blocking;
            Advance();
        }

        void Release()
        {
            blocking = false; In.Scene = false;
            var f = onFree; onFree = null; f?.Invoke();
        }

        public static void Skip() { if (I && I.playing != null) I.Advance(); }
        public static void Stop()
        {
            if (!I) return;
            I.queue.Clear();
            I.voice.Stop();
            I.playing = null; I.blocking = false; In.Scene = false; I.waitFor = null; I.onFree = null;
        }

        void Advance()
        {
            at++;
            voice.Stop();
            if (blocking && freeAt > 0 && at >= freeAt) Release();
            if (playing == null || at >= playing.Count)
            {
                if (onFree != null) Release();
                var d = onDone;
                playing = null;
                d?.Invoke();
                Next();
                return;
            }
            var l = playing[at];
            // the browser build fetches its voices as they're needed; give one a moment to arrive
            if (Web && !webClips.ContainsKey(l.id) && fetching.Contains(l.id)) { waitFor = l.id; waitT = 0; lineLen = float.MaxValue; lineT = 0; return; }
            Say(l);
        }

        void Say(Line l)
        {
            waitFor = null;
            var clip = Clip(l.id);
            lineT = 0;
            float said = clip ? clip.length : 0;
            lineLen = said > .1f ? said + .45f : Mathf.Clamp(l.text.Length * .06f + 1.1f, 2, 7);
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
            if (waitFor != null)
            {
                waitT += Time.unscaledDeltaTime;
                if (webClips.ContainsKey(waitFor) || !fetching.Contains(waitFor) || waitT > 1.5f) Say(playing[at]);
                return;
            }
            lineT += Time.unscaledDeltaTime;
            if (lineT >= lineLen) Advance();
        }

        // ---------------------------------------------------------------- voices on the web
        // The browser build leaves Resources/Voice out of its download (Builder.Web) and ships each line as a small
        // mp3 in StreamingAssets/voice, fetched when the conversation that uses it is queued.
        static bool Web => Application.platform == RuntimePlatform.WebGLPlayer;
        static readonly Dictionary<string, AudioClip> webClips = new Dictionary<string, AudioClip>();
        static readonly HashSet<string> fetching = new HashSet<string>(), asked = new HashSet<string>();
        string waitFor;
        float waitT;

        static AudioClip Clip(string id) => Web ? webClips.GetValueOrDefault(id) : Perf.Took("voice " + id, () => Resources.Load<AudioClip>("Voice/" + id));

        void Fetch(string id)
        {
            if (!Web || !asked.Add(id)) return;
            fetching.Add(id);
            StartCoroutine(Get(id));
        }

        static System.Collections.IEnumerator Get(string id)
        {
            using var r = UnityWebRequestMultimedia.GetAudioClip(Application.streamingAssetsPath + "/voice/" + id + ".mp3", AudioType.MPEG);
            yield return r.SendWebRequest();
            if (r.result == UnityWebRequest.Result.Success)
            {
                // it's here, but the browser still has to decode it, and until then it has no length to time the line by
                var clip = DownloadHandlerAudioClip.GetContent(r);
                for (float t = 0; clip && clip.loadState != AudioDataLoadState.Loaded && clip.loadState != AudioDataLoadState.Failed && t < 3; t += Time.unscaledDeltaTime) yield return null;
                webClips[id] = clip;
            }
            fetching.Remove(id);
        }

        /// How loud the speaker is right now (for mouth movement).
        public static float Loudness
        {
            get
            {
                // browsers can't read back what's playing, so the web build flaps along like a line with no voice
                if (!I || !I.voice.isPlaying || Web) return Current != null ? (Mathf.Sin(Time.time * 18) * .5f + .5f) * .6f : 0;
                var data = new float[128];
                I.voice.GetOutputData(data, 0);
                float s = 0;
                foreach (var d in data) s += d * d;
                return Mathf.Clamp01(Mathf.Sqrt(s / data.Length) * 6);
            }
        }
    }
}
