# Services runit PhoneNAS

Installation (sur le téléphone, après transfert du code) :

```sh
mkdir -p $PREFIX/var/service
ln -s $HOME/phonenas-backend/deploy/termux/services/phonenas-api       $PREFIX/var/service/
ln -s $HOME/phonenas-backend/deploy/termux/services/phonenas-collector $PREFIX/var/service/
ln -s $HOME/phonenas-backend/deploy/termux/services/phonenas-scheduler $PREFIX/var/service/
sv status phonenas-api
```

Redémarrage / arrêt : `sv restart phonenas-api` · `sv stop phonenas-collector`
Logs : stdout/stderr sont redirigés par runit (mettre un fichier `log/run` avec `svlogd` si besoin, Phase 2).
