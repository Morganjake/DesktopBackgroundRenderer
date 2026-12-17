import Clutter from 'gi://Clutter';
import {Extension, InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import {WorkspaceBackground} from 'resource:///org/gnome/shell/ui/workspace.js';

const TARGET_WINDOW_TITLE = 'DesktopBackgroundRenderer';

export default class DesktopBackgroundRendererExtension extends Extension {
    enable() {
        this._injectionManager = new InjectionManager();
        this._workspaceBackgrounds = new Set();
        this._clones = new Map();

        const ext = this;
        this._injectionManager.overrideMethod(
            WorkspaceBackground.prototype,
            '_init',
            originalMethod => {
                return function (...args) {
                    originalMethod.apply(this, args);
                    ext._registerWorkspaceBackground(this);
                };
            }
        );

        global.window_manager.connectObject(
            'map',
            (_wm, actor) => {
                if (this._isTargetActor(actor))
                    this._syncAll();
            },
            this
        );
    }

    disable() {
        global.window_manager.disconnectObject(this);

        if (this._injectionManager) {
            this._injectionManager.clear();
            this._injectionManager = null;
        }

        for (const workspaceBg of this._workspaceBackgrounds) {
            workspaceBg.disconnectObject(this);
            this._detachClone(workspaceBg);
        }

        this._clones.clear();
        this._workspaceBackgrounds.clear();
    }

    _isTargetActor(actor) {
        const metaWindow = actor?.meta_window;
        if (!metaWindow)
            return false;

        return (
            metaWindow.get_title() === TARGET_WINDOW_TITLE ||
            metaWindow.get_role() === TARGET_WINDOW_TITLE
        );
    }

    _findRendererActor(monitorIndex) {
        let fallback = null;
        for (const actor of global.get_window_actors()) {
            if (!this._isTargetActor(actor))
                continue;

            if (actor.meta_window.get_monitor() === monitorIndex)
                return actor;

            if (!fallback)
                fallback = actor;
        }
        return fallback;
    }

    _registerWorkspaceBackground(workspaceBg) {
        this._workspaceBackgrounds.add(workspaceBg);
        workspaceBg.connectObject(
            'destroy',
            () => {
                this._detachClone(workspaceBg);
                this._workspaceBackgrounds.delete(workspaceBg);
            },
            this
        );
        this._attachClone(workspaceBg);
    }

    _attachClone(workspaceBg) {
        this._detachClone(workspaceBg);

        const sourceActor = this._findRendererActor(workspaceBg._monitorIndex);
        if (!sourceActor || !workspaceBg._backgroundGroup)
            return;

        const clone = new Clutter.Clone({
            source: sourceActor,
            x_expand: true,
            y_expand: true,
            reactive: false,
        });

        workspaceBg._backgroundGroup.add_child(clone);
        workspaceBg._backgroundGroup.set_child_above_sibling(clone, null);
        this._clones.set(workspaceBg, clone);

        sourceActor.connectObject(
            'destroy',
            () => {
                this._detachClone(workspaceBg);
            },
            clone
        );

        if (workspaceBg._bgManager) {
            workspaceBg._bgManager.connectObject(
                'changed',
                () => {
                    if (clone.get_parent() === workspaceBg._backgroundGroup)
                        workspaceBg._backgroundGroup.set_child_above_sibling(clone, null);
                },
                clone
            );
        }

        clone.connect('destroy', () => {
            if (this._clones.get(workspaceBg) === clone)
                this._clones.delete(workspaceBg);
        });
    }

    _detachClone(workspaceBg) {
        const clone = this._clones.get(workspaceBg);
        if (!clone)
            return;

        this._clones.delete(workspaceBg);
        clone.destroy();
    }

    _syncAll() {
        for (const workspaceBg of this._workspaceBackgrounds)
            this._attachClone(workspaceBg);
    }
}
