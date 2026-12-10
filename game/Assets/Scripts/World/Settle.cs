using UnityEngine;

namespace BB
{
    /// Drops a thing onto whatever is under it (carved ground included) once that ground's collider exists, so it
    /// neither floats over a dug-out floor nor sinks into it. Keeps checking for a while: terrain colliders stream in.
    public class Settle : MonoBehaviour
    {
        public float Lift;          // extra height above the surface (a lamp's base, say)
        public float Reach = 6;     // how far down to look
        float nextT, until = 30;
        bool done;

        void Update()
        {
            if (done || Time.time < nextT) return;
            nextT = Time.time + .25f;
            if ((until -= .25f) <= 0) { done = true; return; }
            var g = Game.I;
            if (!g) return;
            float bottom = Bottom();
            var p = transform.position;
            var from = new Vector3(p.x, Mathf.Max(p.y, bottom) + 1.2f, p.z);
            if (!Physics.Raycast(from, Vector3.down, out var hit, Reach + 1.2f, g.GroundMask, QueryTriggerInteraction.Ignore)) return;
            transform.position = p + Vector3.up * (hit.point.y + Lift - bottom);
            done = true;
        }

        /// The lowest point of what's drawn (feet, base), in world space.
        float Bottom()
        {
            var rs = GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return transform.position.y;
            float y = float.MaxValue;
            foreach (var r in rs) if (!(r is ParticleSystemRenderer) && r.enabled) y = Mathf.Min(y, r.bounds.min.y);
            return y == float.MaxValue ? transform.position.y : y;
        }
    }
}
