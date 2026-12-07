/**
 * 2D Floor containment and Oriented Bounding Box (OBB) collision resolution
 * in Three.js horizontal (X, Z) world coordinates.
 */

export function pointInPolygonXZ(x, z, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0];
    const zi = poly[i][1];
    const xj = poly[j][0];
    const zj = poly[j][1];
    const intersect =
      zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi + 1e-12) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

export function findRoomAt(x, z, rooms) {
  for (const r of rooms) {
    if (pointInPolygonXZ(x, z, r.polygon_xz)) {
      return r;
    }
  }
  return null;
}

/**
 * Push circle (x, z, radius) out of all solid wall/fixture OBBs.
 * Supports smooth sliding along diagonal and orthogonal walls.
 */
export function resolvePositionXZ(prevX, prevZ, targetX, targetZ, radius, obstacles, rooms) {
  let x = targetX;
  let z = targetZ;

  // Run 3 relaxation passes so corner intersections resolve cleanly
  for (let pass = 0; pass < 3; pass++) {
    for (let i = 0; i < obstacles.length; i++) {
      const ob = obstacles[i];
      const dx = x - ob.cx;
      const dz = z - ob.cz;

      // Project onto OBB local axes u = (ux, uz), v = (-uz, ux)
      const lu = dx * ob.ux + dz * ob.uz;
      const lv = -dx * ob.uz + dz * ob.ux;

      const cu = Math.max(-ob.hx, Math.min(ob.hx, lu));
      const cv = Math.max(-ob.hz, Math.min(ob.hz, lv));

      const du = lu - cu;
      const dv = lv - cv;
      const distSq = du * du + dv * dv;

      if (distSq < radius * radius) {
        if (distSq > 1e-9) {
          const dist = Math.sqrt(distSq);
          const push = radius - dist;
          const nu = du / dist;
          const nv = dv / dist;
          // Convert local push (nu, nv) back to world (wx, wz)
          const wx = nu * ob.ux - nv * ob.uz;
          const wz = nu * ob.uz + nv * ob.ux;
          x += wx * push;
          z += wz * push;
        } else {
          // Center inside OBB: push out along shallowest axis
          const penU = ob.hx + radius - Math.abs(lu);
          const penV = ob.hz + radius - Math.abs(lv);
          if (penU < penV) {
            const sign = lu >= 0 ? 1 : -1;
            x += ob.ux * sign * penU;
            z += ob.uz * sign * penU;
          } else {
            const sign = lv >= 0 ? 1 : -1;
            x += -ob.uz * sign * penV;
            z += ob.ux * sign * penV;
          }
        }
      }
    }
  }

  // Ensure the character stays on a valid apartment/balcony floor slab (with small doorway seam tolerance)
  if (rooms && rooms.length > 0) {
    const onFloor =
      findRoomAt(x, z, rooms) ||
      findRoomAt(x + 0.08, z, rooms) ||
      findRoomAt(x - 0.08, z, rooms) ||
      findRoomAt(x, z + 0.08, rooms) ||
      findRoomAt(x, z - 0.08, rooms);
    if (!onFloor) {
      return { x: prevX, z: prevZ };
    }
  }

  return { x, z };
}
