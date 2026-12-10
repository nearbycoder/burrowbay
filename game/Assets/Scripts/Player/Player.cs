using System.Linq;
using Unity.Mathematics;
using UnityEngine;
using Random = UnityEngine.Random;

namespace BB
{
    /// You. Walks, jumps, flies, climbs, falls, overheats and digs.
    [DefaultExecutionOrder(10)]
    public class Player : MonoBehaviour
    {
        public static Player I;
        public CharacterController cc;
        public Camera cam;
        public Transform head;
        public Light lantern;
        public float yaw, pitch;
        public Vector3 vel;
        public bool grounded;
        public float hp = 100, heat, fuel;
        public float Depth => Mathf.Max(0, -transform.position.y);
        public bool Flying { get; private set; }
        public bool Climbing { get; private set; }
        public bool Digging { get; private set; }
        public float DigAmount;              // 0…1, how hard the tool is working (for sound and the viewmodel)
        public Vector3 DigPoint;
        public bool DigHit;
        float climbT;
        public string DigSound = "sand";
        public event System.Action<Ground.Dug, Vector3> OnDig;
        public event System.Action<float> OnLand;

        float fallFrom, digT, stepT, bob, coyote, hurtT, heatHurtT;
        bool wasGrounded = true;
        public float ShakeAmt;

        void Awake()
        {
            I = this;
            cc = GetComponent<CharacterController>();
        }

        public void Place(Vector3 p, float yawDeg)
        {
            cc.enabled = false;
            transform.position = p;
            cc.enabled = true;
            yaw = yawDeg; pitch = 0; vel = Vector3.zero;
            fallFrom = p.y;
        }

        void Update()
        {
            if (!Game.I || !Game.I.Playing) return;
            float dt = Time.deltaTime;
            Look(dt);
            Unstick();
            Move(dt);
            bool wasDigging = Digging;
            Dig(dt);
            // the spinning heads wind up and down
            if (Digging != wasDigging && Content.Heads.FirstOrDefault(h => h.id == S.head)?.dig is "drill" or "lance" or "quake")
                Sfx.Play(Digging ? "tool_spinup" : "tool_spindown", transform.position, .4f, 1, .15f);
            Body(dt);
            Feel(dt);
        }

        /// The character controller can slip inside rock (a teleport, a mantle into a fresh wall). Inside rock
        /// the ground's surfaces face away from you and you'd fall through the island, so step back out into the air.
        void Unstick()
        {
            var g = Ground.I;
            if (!g) return;
            Vector3 at = transform.position;
            bool Rock(Vector3 p) => g.Has(Vox.ChunkOf(p)) && g.Solid(p);
            if (!Rock(at + Vector3.up * .5f) || !Rock(at + Vector3.up * 1.4f)) return;
            for (float up = .25f; up < 14; up += .25f)
            {
                var p = at + Vector3.up * up;
                if (!Rock(p + Vector3.up * .5f) && !Rock(p + Vector3.up * 1.4f) && !Rock(p + Vector3.up * .1f))
                {
                    cc.enabled = false; transform.position = p; cc.enabled = true;
                    vel = Vector3.zero; fallFrom = p.y;
                    return;
                }
            }
        }

        // ---------------------------------------------------------------- looking
        void Look(float dt)
        {
            var l = In.Look;
            yaw += l.x;
            pitch = Mathf.Clamp(pitch - l.y, -88, 88);
            transform.rotation = Quaternion.Euler(0, yaw, 0);
            head.localRotation = Quaternion.Euler(pitch, 0, 0);
        }

        // ---------------------------------------------------------------- moving
        void Move(float dt)
        {
            float depth = Depth;
            var m = In.Move;
            float speed = Stats.Speed(depth) * (In.Sprint ? 1.45f : 1) * (In.Crouch ? .5f : 1);
            if (Game.I.Weight > 0) speed *= 1 - Game.I.Weight * .08f;   // a full pack slows you a touch
            var want = transform.TransformDirection(new Vector3(m.x, 0, m.y)) * speed;
            float accel = grounded ? 14 : Flying ? 5 : 3.2f;
            vel.x = Mathf.MoveTowards(vel.x, want.x, accel * speed * dt);
            vel.z = Mathf.MoveTowards(vel.z, want.z, accel * speed * dt);

            Climbing = Ladder.Near(transform.position, out var ladder);
            float gravity = 22 * Stats.Gravity;
            bool wasFlying = Flying;
            Flying = false;
            if (Climbing)
            {
                // on a rope ladder: up and down with look direction and move
                float up = m.y * (pitch < 35 ? 1 : -1) * 3.2f + (In.Jump ? 3.2f : 0) - (In.Crouch ? 3.2f : 0);
                vel.y = Mathf.MoveTowards(vel.y, up, 20 * dt);
                vel.x *= .5f; vel.z *= .5f;
                fallFrom = transform.position.y;
                if (Mathf.Abs(vel.y) > .8f && (climbT -= dt) <= 0) { climbT = .42f; Sfx.Play("climb", transform.position, .45f); }
            }
            else
            {
                if (grounded) coyote = .12f; else coyote -= dt;
                if (In.JumpDown && coyote > 0)
                {
                    vel.y = Mathf.Sqrt(2 * gravity * Stats.Jump);
                    coyote = 0;
                    Sfx.Play("jump", transform.position, .5f);
                }
                else if (In.Jump && !grounded && vel.y < 2.5f && Stats.Jetpack && fuel > 0)
                {
                    Flying = true;
                    float thrust = 30 + S.Gear("jetpack") * 1.4f;
                    vel.y = Mathf.Min(vel.y + thrust * dt, 7 + S.Gear("jetpack") * .6f);
                    fuel = Mathf.Max(0, fuel - dt);
                    fallFrom = transform.position.y;
                    if (fuel <= 0) Sfx.Play("jetpack_empty", transform.position, .7f);
                }
                vel.y -= gravity * dt;
                vel.y = Mathf.Max(vel.y, -55);
            }
            if (Flying && !wasFlying) Sfx.Play("jetpack_start", transform.position, .55f, 1, .3f);
            Sfx.Loop("jetpack_loop", Flying ? .55f : 0, transform.position);

            // mantle: walking into a ledge a little above you climbs onto it
            if (!Climbing && m.y > .5f && vel.y < 2.5f && Ledge(out float top)) vel.y = Mathf.Max(vel.y, Mathf.Sqrt(2 * gravity * (top + .3f)));

            var step = vel * dt;
            // never fall more than a couple of metres a frame, or into ground that hasn't got its collision yet
            if (step.y < 0)
            {
                step.y = Mathf.Max(step.y, -2.5f);
                var g = Ground.I;
                if (g && (!g.Ready(transform.position + Vector3.up * (step.y - .3f)) || !g.Ready(transform.position + Vector3.up * .5f)))
                {
                    step.y = 0;
                    vel.y = Mathf.Max(vel.y, -4);
                }
            }
            var flags = cc.Move(step);
            grounded = (flags & CollisionFlags.Below) != 0;
            if ((flags & CollisionFlags.Above) != 0 && vel.y > 0) vel.y = 0;
            if (grounded)
            {
                if (!wasGrounded) Land();
                vel.y = -2;
                fallFrom = transform.position.y;
                if (fuel < Stats.Fuel) fuel = Mathf.Min(Stats.Fuel, fuel + dt * (Depth < 1 ? 4 : .6f));
            }
            else if (transform.position.y > fallFrom) fallFrom = transform.position.y;
            wasGrounded = grounded;

            // footsteps
            float hs = new Vector2(cc.velocity.x, cc.velocity.z).magnitude;
            if (grounded && hs > .5f)
            {
                stepT -= dt * hs / 2.2f;
                bob += dt * hs * 1.6f;
                if (stepT <= 0)
                {
                    stepT = 1;
                    Sfx.Play(StepSound(), transform.position, .32f, Random.Range(.9f, 1.1f));
                }
            }
            // never fall out of the world
            if (transform.position.y < -Vox.Bottom - 30 || float.IsNaN(transform.position.y)) Game.I.Blackout("fell");
        }

        bool Ledge(out float height)
        {
            height = 0;
            int mask = Game.I.GroundMask;
            var f = transform.forward;
            var origin = transform.position + Vector3.up * 2.1f + f * (cc.radius + .32f);
            if (!Physics.Raycast(origin, Vector3.down, out var h, 2.1f, mask, QueryTriggerInteraction.Ignore) || h.normal.y < .55f) return false;
            height = h.point.y - transform.position.y;
            if (height < .4f || height > 1.8f) return false;
            // room to stand on it
            return !Physics.CheckCapsule(h.point + Vector3.up * (cc.radius + .08f), h.point + Vector3.up * (cc.height - cc.radius), cc.radius * .85f, mask, QueryTriggerInteraction.Ignore);
        }

        string StepSound()
        {
            var p = transform.position;
            if (p.y > -.3f && (Mathf.Abs(p.x) > 17 || Mathf.Abs(p.z) > 17) && p.z > 20) return "step_wood";
            var st = Content.At(Depth);
            return st.n <= 3 ? "step_sand" : st.n == 8 ? "step_crystal" : "step_stone";
        }

        void Land()
        {
            float h = fallFrom - transform.position.y;
            OnLand?.Invoke(h);
            float safe = 3.5f + Stats.Jump * 2.2f;
            if (h > safe)
            {
                float dmg = (h - safe) * 9 * Stats.FallMul;
                if (dmg > 1)
                {
                    Hurt(dmg, "fall");
                    Sfx.Play("land_hard", transform.position, .9f);
                    ShakeAmt = Mathf.Min(1, dmg / 40);
                    In.Rumble(.6f, .3f, .25f);
                }
            }
            else if (h > 1.2f) Sfx.Play("land_soft", transform.position, .5f);
        }

        // ---------------------------------------------------------------- digging
        void Dig(float dt)
        {
            Digging = false;
            DigHit = false;
            DigAmount = Mathf.MoveTowards(DigAmount, 0, dt * 4);
            if (!In.Fire || Game.I.Busy) return;
            Digging = true;
            float reach = 2.6f + Stats.DigRadius * .6f;
            var ray = new Ray(cam.transform.position, cam.transform.forward);
            if (!Physics.Raycast(ray, out var hit, reach, Game.I.GroundMask, QueryTriggerInteraction.Ignore))
            {
                DigAmount = Mathf.MoveTowards(DigAmount, .4f, dt * 4);
                return;
            }
            DigHit = true;
            DigPoint = hit.point;
            float depth = Mathf.Max(0, -hit.point.y);
            int hard = Content.Hardness(depth);
            float rate = Stats.DigRate(depth, hard);
            DigAmount = Mathf.MoveTowards(DigAmount, 1, dt * 6);
            DigSound = Content.At(depth).dig;
            digT -= dt * rate;
            // a slow frame (or a fast clock) can owe more than one bite
            for (int bite = 0; bite < 3 && digT <= 0; bite++)
            {
                digT += 1;
                float r = Stats.DigRadius;
                if (Random.value < Stats.DoubleTap) r *= 1.6f;
                // carve a little into the surface so each bite takes a scoop
                var c = hit.point + ray.direction * (r * .45f);
                var res = Ground.I.Carve(c, r, Stats.Tier);
                OnDig?.Invoke(res, c);
                Game.I.Dug(res, c, r);
                if (bite == 0 && !Physics.Raycast(ray, out hit, reach, Game.I.GroundMask, QueryTriggerInteraction.Ignore)) break;
            }
            if (digT < 0) digT = 0;
        }

        // ---------------------------------------------------------------- body: heat and health
        State S => Game.S;
        void Body(float dt)
        {
            float depth = Depth;
            var st = Content.At(depth);
            float hpMax = Stats.Hp(depth), heatMax = Stats.HeatMax;
            float gain = depth > 5 ? st.heat * Stats.HeatGain(depth) : -30;
            if (Game.I.NearLava(transform.position)) gain += 18 * Stats.HeatGain(depth);
            if (Game.I.CoolT > 0) gain = Mathf.Min(gain, -40);
            if (gain > 0) heat += gain * dt;
            else heat = Mathf.Max(0, heat + (gain < 0 ? gain : -6) * dt);
            heat = Mathf.Min(heat, heatMax * 1.05f);
            if (heat >= heatMax)
            {
                heatHurtT -= dt;
                if (heatHurtT <= 0) { heatHurtT = .5f; Hurt(6 + depth * .012f, "heat"); }
            }
            if (depth < 1) hp = Mathf.Min(hpMax, hp + dt * 25);
            else hp = Mathf.Min(hpMax, hp + dt * .4f);
            hurtT -= dt;
        }

        public void Hurt(float amount, string why)
        {
            if (Game.I.God) return;
            hp -= amount;
            hurtT = .3f;
            Sfx.Play("hurt", transform.position, .7f);
            Game.I.Flash(new Color(1, .1f, .1f, Mathf.Clamp01(amount / 40) * .5f + .15f));
            if (hp <= 0)
            {
                if (Stats.SecondWind > 0 && !Game.I.WindUsed)
                {
                    Game.I.WindUsed = true;
                    hp = Stats.Hp(Depth) * .3f;
                    Ui.Toast("Second Wind!", "charm_wind");
                    return;
                }
                Game.I.Blackout(why);
            }
        }

        // ---------------------------------------------------------------- camera feel
        Vector3 shakeOff;
        void Feel(float dt)
        {
            ShakeAmt = Mathf.MoveTowards(ShakeAmt, 0, dt * 2.5f);
            float s = ShakeAmt * ShakeAmt * Settings.Shake * .14f;
            shakeOff = new Vector3(Mathf.PerlinNoise(Time.time * 25, 0) - .5f, Mathf.PerlinNoise(0, Time.time * 25) - .5f, 0) * s;
            float b = Settings.Bob && grounded ? Mathf.Sin(bob * 2) * .035f : 0;
            float sway = Settings.Bob && grounded ? Mathf.Cos(bob) * .02f : 0;
            cam.transform.localPosition = new Vector3(sway, b, 0) + shakeOff;
            float fov = Settings.Fov + (In.Sprint && cc.velocity.magnitude > 4 ? 6 : 0) + (Flying ? 4 : 0);
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, fov, dt * 6);
            if (lantern)
            {
                float r = Stats.Light;
                lantern.range = r;
                lantern.intensity = Mathf.Lerp(0, 2.4f, Mathf.InverseLerp(1.5f, 6, Depth));
                lantern.enabled = lantern.intensity > .01f;
            }
        }
    }
}
